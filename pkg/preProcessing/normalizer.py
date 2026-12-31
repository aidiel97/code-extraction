import re
from urllib.parse import urlparse

import numpy as np
import pandas as pd

from helpers.common.columns import aliasDict, datasetColumns
from helpers.utilities.text import getText
from pkg.preProcessing.advisory import commitPattern, createSession, fetchCommitDiff
from pkg.preProcessing.diff import splitDiffByFile
from pkg.preProcessing.language import extensionDict, getLanguage, packagePattern
from pkg.preProcessing.vulnerability import cwePattern, emptyTypes, getTypeFromText, getVulnerabilityType

safeLabels = [
  'safe', 'fixed', 'benign', 'clean', '0', 'false', 'no', 'negative', 'patched',
  'non-vulnerable', 'non_vulnerable', 'secure', 'none',
]
vulnerableLabels = [
  'vulnerable', 'vuln', 'unsafe', '1', 'true', 'yes', 'positive', 'buggy', 'flawed', 'insecure',
]
invalidCodes = ['', '404: not found', 'not found', 'null', 'none', 'nan']

functionPatterns = [
  r'\bdef\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(',
  r'\bfunction\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(',
  r'\bfunc\s+(?:\([^)]+\)\s*)?([A-Za-z_][A-Za-z0-9_]*)\s*\(',
  r'\bfn\s+([A-Za-z_][A-Za-z0-9_]*)\s*[<(]',
]
controlFlowNames = ['if', 'for', 'foreach', 'while', 'switch', 'catch', 'return', 'do', 'else']

#return the normalized dataset and the total of advisories without commit diff
def normalizeDataset(raw_df):
  columnDict = {re.sub(r'[\s\-]+', '_', str(col).strip().lower()): col for col in raw_df.columns}
  rows = raw_df.to_dict('index')
  totalSkipped = 0
  if 'vulnerable_code' in columnDict and 'fixed_code' in columnDict:
    result = normalizePairs(list(rows.values()), columnDict)
  else:
    session = createSession()
    result = [normalizeRow(row, i, columnDict, session) for i, row in rows.items()]
    totalSkipped = result.count(None)
    result = [row for row in result if row is not None]

  return pd.DataFrame(result, columns=datasetColumns), totalSkipped

##### dataset with vulnerable and fixed code
def normalizePairs(rows, columnDict):
  isDiffDataset = 'diff_with_context' in columnDict
  #the function name in this dataset is for the whole commit, not for each file
  isMultiFile = isDiffDataset and ('repo_url' in columnDict or 'file_paths' in columnDict)
  if isDiffDataset:
    rows = [fileRow for row in rows for fileRow in expandDiff(row, columnDict)]

  result = []
  for i, row in enumerate(rows):
    get = lambda name: getText(row.get(columnDict.get(name, name)))
    vulnerableCode, fixedCode = get('vulnerable_code'), get('fixed_code')

    method = get('method')
    if isMultiFile or method.strip() == '':
      method = '' if isMultiFile else getFirstText(get, ['function_name', 'func_name', 'symbol'])
      method = method or getMethodName(vulnerableCode or fixedCode, 'snippet_'+str(i) if isMultiFile else '')

    vulnerabilityType = get('vulnerability_type')
    if vulnerabilityType.strip().lower() in emptyTypes or cwePattern.search(vulnerabilityType):
      vulnerabilityType = getVulnerabilityType(row, columnDict)

    result.append({
      'cve_id': get('cve_id'),
      'vulnerability_type': vulnerabilityType,
      'language': get('language'),
      'file': get('file') or getFilePaths(row.get(columnDict.get('file_paths'))),
      'method': method,
      'vulnerable_code': vulnerableCode,
      'fixed_code': fixedCode,
      'commit_hash': getFirstText(get, aliasDict['commitHash']),
      'repo': get('repo') or getRepoFromUrl(get('repo_url')),
      'commit_msg': get('commit_msg'),
      'granularity': get('granularity') or 'method',
    })
  return result

#one commit can change many files, so each file becomes one row
def expandDiff(row, columnDict):
  files = splitDiffByFile(getText(row.get(columnDict['diff_with_context'])))
  if len(files) == 0:
    return [row]

  summary = getText(row.get(columnDict.get('cve_description')))
  return [{
    **row,
    columnDict['vulnerable_code']: vulnerableCode,
    columnDict['fixed_code']: fixedCode,
    columnDict.get('file', 'file'): filePath,
    columnDict.get('language', 'language'): getLanguage('', vulnerableCode or fixedCode, filePath, summary),
  } for filePath, vulnerableCode, fixedCode in files]

##### dataset with single code or advisory link
#return None when the row only has an advisory without commit diff
def normalizeRow(row, i, columnDict, session):
  def get(role):
    column = next((columnDict[name] for name in aliasDict[role] if name in columnDict), None)
    return getText(row.get(column))

  summary = getText(row.get(columnDict.get('summary')))
  title, link, severity = get('message'), get('link'), get('severity')
  description = (title+' '+summary).strip()

  vulnerableCode, fixedCode, code = [
    '' if value.strip().lower() in invalidCodes else value
    for value in [get('vulnerableCode'), get('fixedCode'), get('code')]
  ]
  filePath = getFilePaths(get('file')) or getFilePaths(row.get(columnDict.get('file_paths')))
  language = getLanguage(get('language'), vulnerableCode or code or fixedCode, filePath, summary)
  commitHash = getFirstText(lambda name: getText(row.get(columnDict.get(name))), aliasDict['commitHash'])
  commitLink = commitPattern.search(link)
  if commitLink:
    commitHash = commitHash or commitLink.group(2)
  granularity = getText(row.get(columnDict.get('granularity'))).strip()

  sourceType = getVulnerabilityType(row, columnDict)
  vulnerabilityType = sourceType or getTypeFromText(description, vulnerableCode or code, severity or 'Vulnerability')

  if not vulnerableCode and not fixedCode and code:
    if isSafe(get('safety'), sourceType):
      fixedCode, vulnerabilityType = code, 'none'
    else:
      vulnerableCode = code
    granularity = granularity or ('method' if '\n' in code.strip() else 'statement')
  elif not vulnerableCode and not fixedCode and (link or description):
    commitDiff = fetchCommitDiff(link, session)
    if commitDiff is None:
      return None
    vulnerableCode, fixedCode, sha = commitDiff
    commitHash = commitHash or sha

  extension = extensionDict.get(language, 'txt')
  if filePath == '':
    filePath = 'file_'+str(i)+'.'+extension
  elif filePath.isdigit(): #some datasets only have the line number
    filePath = 'line_'+filePath+'_'+str(i)+'.'+extension

  return {
    'cve_id': get('cve').strip() or getAdvisoryId(summary+' '+title+' '+link, i),
    'vulnerability_type': vulnerabilityType,
    'language': language,
    'file': filePath,
    'method': get('method').strip() or getMethodName(vulnerableCode or fixedCode, 'snippet_'+str(i)),
    'vulnerable_code': vulnerableCode,
    'fixed_code': fixedCode,
    'commit_hash': commitHash,
    'repo': getRepo(get('repo').strip(), getText(row.get(columnDict.get('repo_url'))), summary, link),
    'commit_msg': title or summary,
    'granularity': granularity or 'method',
  }

def isSafe(safety, sourceType):
  safety = safety.strip().lower()
  if safety == '':
    return sourceType.strip().lower() in safeLabels
  return safety in safeLabels and safety not in vulnerableLabels

##### value of each column
def getFirstText(get, names):
  return next((get(name).strip() for name in names if get(name).strip()), '')

def getAdvisoryId(text, i):
  match = re.search(r'CVE-\d{4}-\d+|GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}', text, re.IGNORECASE)
  return match.group(0) if match else 'ROW-'+str(i)

def getMethodName(code, default):
  for pattern in functionPatterns:
    match = re.search(pattern, code)
    if match and match.group(1).lower() not in controlFlowNames:
      return match.group(1)
  return default

def getRepo(repo, repoUrl, summary, link):
  if repo == '' or repo == repoUrl.strip():
    repo = getRepoFromUrl(repoUrl) or repo
  if repo:
    return repo
  commitLink = commitPattern.search(link)
  if commitLink:
    return commitLink.group(1)
  package = packagePattern.search(summary)
  return package.group(1).strip() if package else link

#example: https://github.com/owner/name.git becomes owner/name
def getRepoFromUrl(url):
  url = url.strip()
  if url == '':
    return ''
  parsed = urlparse(url if '://' in url else 'https://'+url)
  if not parsed.netloc:
    return url.rstrip('/')
  path = re.sub(r'\.git$', '', parsed.path.strip('/'), flags=re.IGNORECASE)
  if parsed.netloc.lower().endswith('github.com'):
    return path
  return (parsed.netloc+'/'+path).rstrip('/')

#a list of paths is saved as one text, separated by ;
def getFilePaths(value):
  if isinstance(value, (list, tuple, np.ndarray)):
    return ';'.join(str(path).strip() for path in value if str(path).strip())
  text = getText(value).strip()
  paths = re.findall(r'[\'"]([^\'"]+)[\'"]', text) if text.startswith(('[', '(')) else []
  return ';'.join(path.strip() for path in paths if path.strip()) or text
