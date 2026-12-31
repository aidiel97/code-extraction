import fnmatch
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from helpers.common.globalConfig import MIN_VULNERABILITY_SCORE
from pkg.preProcessing.language import unknownLanguages

fileExtensionDict = {
  'go': ['.go'],
  'python': ['.py', '.pyi'],
  'javascript': ['.js', '.jsx', '.mjs', '.cjs'],
  'typescript': ['.ts', '.tsx'],
  'php': ['.php', '.phtml', '.inc', '.phps'],
}
excludedFiles = ['*.min.js', '*.min.css']
excludedFolders = ['vendor/', 'node_modules/', 'dist/', 'third_party/']

#example: test/user.js, tests/test_user.py, user.spec.ts
testFilePattern = re.compile(r'(?:^|[/_.\-])(?:tests?|specs?|__tests__)(?:[/_.\-]|$)', re.IGNORECASE)

def isTestFile(filePath):
  return testFilePattern.search(filePath.replace('\\', '/')) is not None

#a low score means that the change is probably not a vulnerability fix
def filterScore(raw_df):
  if 'vulnerability_score' not in raw_df.columns:
    return raw_df, Counter()
  isLow = pd.to_numeric(raw_df['vulnerability_score'], errors='coerce') < MIN_VULNERABILITY_SCORE
  return raw_df[~isLow], Counter({'low vulnerability score': int(isLow.sum())})

#return the reason to skip the code, or an empty string when it can be extracted
def getSkipReason(language, filePath, vulnerableCode, fixedCode):
  if language in unknownLanguages:
    return 'unknown language'
  if language not in fileExtensionDict:
    return 'unsupported language'

  filePath = filePath.replace('\\', '/').lower()
  #file_1.txt is a generated name, not a path from the dataset
  if filePath and not re.fullmatch(r'file_\d+\.txt', filePath):
    fileName = filePath.rsplit('/', 1)[-1]
    if any(folder in filePath for folder in excludedFolders) or any(fnmatch.fnmatch(fileName, p) for p in excludedFiles):
      return 'minified or vendor file'
    if Path(filePath).suffix not in fileExtensionDict[language]:
      return 'file extension does not match the language'

  if vulnerableCode.strip() == '' and fixedCode.strip() == '':
    return 'no code'
  return ''
