import re
from pathlib import Path

from pkg.language.domain import parseCode, parserDict

languageAliasDict = {
  'python': ['python', 'py', 'python3', 'pip', 'pypi'],
  'javascript': ['javascript', 'js', 'mjs', 'cjs', 'jsx', 'node', 'nodejs', 'npm'],
  'typescript': ['typescript', 'ts', 'tsx'],
  'php': ['php', 'phpt', 'phtml', 'ctp', 'composer', 'packagist'],
  'go': ['go', 'golang'],
  'java': ['java', 'maven', 'gradle', 'jar'],
  'c': ['c', 'h', 'cpp', 'c++', 'cc', 'cxx', 'hpp', 'hh'],
  'rust': ['rust', 'rs', 'cargo', 'crates.io'],
}
languageDict = {alias: language for language, aliases in languageAliasDict.items() for alias in aliases}

extensionDict = {
  'python': 'py', 'javascript': 'js', 'typescript': 'ts', 'php': 'php',
  'go': 'go', 'java': 'java', 'c': 'c', 'rust': 'rs',
}

unknownLanguages = ['', 'unknown', 'none', 'nan']

#the order matters, the first language with a matching pattern is used
languagePatterns = [
  ('php', r'<\?php|<\?=|\$this->|\$_GET|\$_POST|mysqli_|\$[A-Za-z_][A-Za-z0-9_]*\s*='),
  ('go', r'\bfunc\s+(?:\([^)]+\)\s*)?[A-Za-z_]| := |fmt\.Sprintf|err != nil'),
  ('java', r'public class |System\.out\.|throws |ArrayList<'),
  ('rust', r'\b(?:pub\s+)?fn\s+[A-Za-z_]|let mut |::new\('),
  ('c', r'#include|malloc\(|sizeof\(|\bchar\s*\*'),
  ('javascript', r'document\.|window\.|alert\(|console\.log|\.innerHTML|connection\.query\(|require\(|module\.exports|===|!==|const |let |var |=>'),
  ('python', r'def |import |from |cursor\.execute|db\.execute|os\.system|subprocess\.|shlex\.|pickle\.loads|yaml\.load|render_template|elif |except '),
]

#example: "was published for ghost (npm)"
packagePattern = re.compile(r'published\s+for\s*([^\s(]+)\s*\(([^)]+)\)', re.IGNORECASE)

def getLanguage(rawLanguage, code='', filePath='', summary=''):
  cleaned = rawLanguage.strip().lower()
  if cleaned in languageDict:
    return languageDict[cleaned]
  if cleaned not in unknownLanguages+['other']:
    return cleaned

  extension = Path(filePath).suffix.lstrip('.').lower()
  if extension in languageDict:
    return languageDict[extension]

  package = packagePattern.search(summary)
  if package:
    ecosystem = package.group(2).strip().lower()
    return languageDict.get(ecosystem, ecosystem)
  for token in re.findall(r'\(([^)]+)\)', summary):
    if token.strip().lower() in languageDict:
      return languageDict[token.strip().lower()]

  #a guess is only used when the code is valid in that language, otherwise C code can be read as Python
  language = getLanguageFromCode(code)
  if language in parserDict and parseCode(code, language)[0].has_error:
    return 'unknown'
  return language

def getLanguageFromCode(code):
  code = code.strip()
  if code == '':
    return ''

  for language, pattern in languagePatterns:
    if re.search(pattern, code):
      return language

  if code.endswith(';'):
    return 'javascript'
  #example: query = 'SELECT * FROM users WHERE email = ' + email
  if re.match(r'^[A-Za-z_][A-Za-z0-9_]*\s*=\s*[\'"]SELECT\b', code, re.IGNORECASE):
    return 'python'
  return 'unknown'
