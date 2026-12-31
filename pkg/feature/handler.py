import hashlib
import re
from collections import Counter

import pandas as pd

from helpers.common.columns import codeFileColumns, datasetColumns, featureFileColumns, infoFileColumns, sinkColumns
from helpers.common.globalConfig import CLEAN_DATASETS
from pkg.feature.extractor import extractFeatures
from pkg.preProcessing.filter import filterScore, getSkipReason, isTestFile
from pkg.preProcessing.normalizer import normalizeDataset
from pkg.statement.labeler import labelTrees
from pkg.statement.tree import buildStatementTree, flattenStatements

#rows with the same values are the same pair, also when they come from different datasets
pairKeyColumns = ['cve_id', 'commit_hash', 'language', 'file', 'method', 'vulnerable_code', 'fixed_code']

#one part of a dataset, from the original rows to the statements
def extractPart(raw_df, datasetName):
  data_df, skipped = filterScore(raw_df)
  data_df, totalSkipped = normalizeDataset(data_df)
  statement_df, code_df, skippedCode = extractStatements(data_df, datasetName)
  skipped['no code'] += totalSkipped
  return len(raw_df), statement_df, code_df, skipped+skippedCode

#data_df must be normalized
#return the statements, the codes, and a Counter with the total of skipped data
def extractStatements(data_df, datasetName):
  isDuplicate = data_df.duplicated(subset=pairKeyColumns)
  skipped = Counter({'duplicate input': int(isDuplicate.sum())})
  isClean = datasetName.lower() in CLEAN_DATASETS
  statements, codes = [], []
  for index, row in data_df[~isDuplicate][datasetColumns].to_dict('index').items():
    language = row['language'].strip().lower()
    reason = getSkipReason(language, row['file'], row['vulnerable_code'], row['fixed_code'])
    if reason == '' and isClean and isTestFile(row['file']):
      reason = 'test file'
    if reason == '':
      try:
        rowStatements, rowCodes = extractRow(row, language, datasetName, skipped)
        reason = '' if rowStatements else 'no statement'
        if rowStatements:
          statements.extend(rowStatements)
          codes.extend(rowCodes)
      except Exception as e: #one broken code must not stop the whole dataset
        print('Extraction failed at row '+str(index)+': '+str(e))
        reason = 'extraction failed'
    if reason:
      skipped[reason] += 1

  statement_df = pd.DataFrame(statements, columns=list(dict.fromkeys(infoFileColumns+featureFileColumns)))
  return statement_df, pd.DataFrame(codes, columns=codeFileColumns+['content_id']), +skipped

#the id does not contain the version, because it would reveal the label
def getId(*values):
  return hashlib.sha256('\0'.join(values).encode('utf-8')).hexdigest()[:16]

def extractRow(row, language, datasetName, skipped):
  pairId = getId(*[row[column] for column in pairKeyColumns])
  vulnerableCode, fixedCode = row['vulnerable_code'], row['fixed_code']
  versions = [('vulnerable', vulnerableCode), ('fixed', fixedCode)]
  if vulnerableCode.strip() == fixedCode.strip():
    versions = [('unchanged', vulnerableCode)]
  versions = [(version, code) for version, code in versions if code.strip()]
  hasFix = vulnerableCode.strip() != '' and fixedCode.strip() != ''

  treeDict = {}
  for version, code in versions:
    unknownNodes = Counter()
    treeDict[version] = buildStatementTree(code, language, getId(pairId, version), unknownNodes)
    for name, total in unknownNodes.items():
      skipped['unknown node: '+name] += total
  if len(treeDict) == 2:
    labelTrees(treeDict['vulnerable'], treeDict['fixed'])

  pairInfo = {'pair_id': pairId, 'has_fix': hasFix}
  #the status is for the whole pair, so it is the same for both labels
  parseStatus = 'failed' if any(tree['parseStatus'] == 'failed' for tree in treeDict.values()) else 'ok'
  codeInfo = {
    **{column: row[column] for column in ['cve_id', 'commit_hash', 'repo', 'method']},
    'dataset': datasetName,
    #same value for the same codes, also when the commit, file, or space is different
    'content_id': getId(*[re.sub(r'\s+', '', code) for code in [vulnerableCode, fixedCode]]),
    'language': language,
    'file_path': row['file'],
    'vulnerability_type': getVulnerabilityType(row),
  }
  statements, codes = [], []
  for version, code in versions:
    tree = treeDict[version]
    rows = getStatementRows(tree, version, getVulnerabilityType(row), hasFix)
    statements.extend({**statement, **pairInfo, 'code_id': tree['codeId'], 'parse_status': parseStatus} for statement in rows)
    codes.append({
      **codeInfo, **pairInfo,
      'code_id': tree['codeId'],
      'version': version,
      'parse_status': tree['parseStatus'],
      'num_statements': tree['totalId'],
      'code': code,
    })
  return statements, codes

def getVulnerabilityType(row):
  value = row['vulnerability_type'].strip()
  return 'unknown' if value.lower() in ['', 'nan', 'none'] else value

#add the label and the origin to the features
def getStatementRows(tree, version, vulnerabilityType, hasFix):
  rows = []
  statements = [statement for unit in tree['units'] for statement in flattenStatements(unit['statements'])]
  for statement, feature in zip(statements, extractFeatures(tree)):
    if statement['isShared']: #already saved from the vulnerable code
      continue
    fixedStatement = statement['fixedStatement'] or {}
    rows.append({
      **feature,
      'origin': 'both' if fixedStatement or version == 'unchanged' else version,
      'fixed_line_start': fixedStatement.get('lineStart'),
      'fixed_line_end': fixedStatement.get('lineEnd'),
      'label': statement['label'],
      'label_source': statement['labelSource'],
    })
  if version == 'vulnerable' and not hasFix:
    labelBySink(rows)
  return [{**row, 'vulnerability_type': vulnerabilityType if row['label'] else 'none'} for row in rows]

#without fixed code there is nothing to compare, so the sink statements are the vulnerable ones
#when there is no sink, all statements are vulnerable
def labelBySink(rows):
  hasSink = [any(row[column] for column in sinkColumns) for row in rows]
  isAll = len(rows) == 1 or not any(hasSink)
  for row, isSink in zip(rows, hasSink):
    if isAll or isSink:
      row['label'] = 1
      row['label_source'] = 'unpaired' if isAll else 'sink'
