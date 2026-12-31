import re

#return the code before and after the change
def splitDiff(patch):
  vulnerableLines, fixedLines = [], []
  for line in patch.splitlines():
    if line.startswith(('@@', '---', '+++')):
      continue
    if not line.startswith('+'):
      vulnerableLines.append(line[1:] if line.startswith(('-', ' ')) else line)
    if not line.startswith('-'):
      fixedLines.append(line[1:] if line.startswith(('+', ' ')) else line)
  return '\n'.join(vulnerableLines).strip(), '\n'.join(fixedLines).strip()

#return (file path, vulnerable code, fixed code) for each changed file
def splitDiffByFile(diff):
  result = []
  for chunk in re.split(r'(?m)^(?=diff --git )', diff):
    header = re.search(r'(?m)^diff --git a/(.*?) b/(.*?)\s*$', chunk)
    if header is None:
      continue
    lines = [line for line in chunk.splitlines() if line.startswith(('@@', ' ', '+', '-'))]
    vulnerableCode, fixedCode = splitDiff('\n'.join(lines))
    if vulnerableCode or fixedCode:
      result.append((header.group(2).strip().strip('"'), vulnerableCode, fixedCode))
  return result
