import ast
import re
import warnings

from pkg.language.node import getAllNodes, getFieldText, getNodeText

namedFunctionTypes = ['function_definition', 'function_declaration', 'method_declaration', 'method_definition']

javascriptStringMethods = ('.lastIndexOf', '.indexOf', '.slice', '.substring', '.toLowerCase', '.toUpperCase')

requirePattern = r'\b(?:const|let|var)\s+([\w$]+)\s*=\s*require\(\s*[\'"]([^\'"]+)[\'"]\s*\)'
requireItemsPattern = r'\b(?:const|let|var)\s*\{([^}]+)\}\s*=\s*require\(\s*[\'"]([^\'"]+)[\'"]\s*\)'
importPattern = r'\bimport\s+([^;\n]+?)\s+from\s+[\'"]([^\'"]+)[\'"]'
importItemsPattern = r'\bimport\s*\{([^}]+)\}\s*from\s*[\'"]([^\'"]+)[\'"]'
awaitExecPattern = r'\bawait\s+exec\s*\('

childProcessCalls = ['exec', 'execSync', 'spawn', 'spawnSync', 'execFile']

#information of the whole code, collected once because it is the same for every statement
def getCodeContext(tree):
  code = getNodeText(tree['rootNode'])
  language = 'javascript' if tree['language'] == 'typescript' else tree['language']
  importDict = {
    name: 'stdlib' if isStdlib(module, tree['schema']) else 'third_party'
    for name, module in importReaderDict[language](code)
  }
  functions = [node for node in getAllNodes(tree['rootNode']) if node.type in namedFunctionTypes]
  if language == 'javascript' and re.search(awaitExecPattern, code):
    importDict['exec'] = 'stdlib'
  return {
    'importDict': importDict,
    'functionNames': {getFieldText(function, 'name') for function in functions},
    'childProcessNames': getChildProcessNames(code) if language == 'javascript' else set(),
  }

def isStdlib(module, schema):
  return re.split(r'[./]', module.removeprefix('node:'), maxsplit=1)[0].lower() in schema['stdlibPrefixes']

##### imported names, return a list of (name in the code, module)
def readPythonImports(code):
  try:
    with warnings.catch_warnings():
      warnings.simplefilter('ignore') #invalid escape in the analyzed code
      items = list(ast.walk(ast.parse(code)))
  except (SyntaxError, ValueError):
    return []

  result = []
  for item in items:
    if isinstance(item, ast.Import):
      result.extend((alias.asname or alias.name.split('.')[0], alias.name) for alias in item.names)
    elif isinstance(item, ast.ImportFrom) and item.module:
      result.extend((alias.asname or alias.name, item.module) for alias in item.names)
  return result

def readJavascriptImports(code):
  result = []
  for names, module in re.findall(importPattern, code):
    default = names.split(',')[0].strip()
    if default and not default.startswith(('{', '*')):
      result.append((default, module))
    for allName, name, alias in re.findall(r'\*\s+as\s+([\w$]+)|([\w$]+)(?:\s+as\s+([\w$]+))?', names):
      if (allName or alias or name) not in ['type', 'as']:
        result.append((allName or alias or name, module))
  result.extend(re.findall(requirePattern, code))
  result.extend(readItems(requireItemsPattern, ':', code))
  result.extend(readItems(importItemsPattern, ' as ', code))
  return result

#example: const { exec: run } = require('child_process')
def readItems(pattern, separator, code):
  result = []
  for items, module in re.findall(pattern, code):
    for item in items.split(','):
      name, _, alias = item.strip().partition(separator)
      result.append((alias.strip() or name.strip(), module))
  return result

def readGoImports(code):
  imports = re.findall(r'(?m)^\s*(?:(\w+)\s+)?[\'"]([^\'"]+)[\'"]', code)
  return [(alias or module.rstrip('/').rsplit('/', 1)[-1], module) for alias, module in imports]

def readPhpImports(code):
  imports = re.findall(r'(?mi)^\s*use\s+([\\\w]+)(?:\s+as\s+(\w+))?\s*;', code)
  return [(alias or name.rsplit('\\', 1)[-1], name) for name, alias in imports]

importReaderDict = {
  'python': readPythonImports,
  'javascript': readJavascriptImports,
  'go': readGoImports,
  'php': readPhpImports,
}

#names that execute a process, because they come from the child_process module
def getChildProcessNames(code):
  isChildProcess = lambda module: module.removeprefix('node:') == 'child_process'
  names = {'exec'} if re.search(awaitExecPattern, code) else set()
  for name, module in re.findall(requirePattern, code):
    if isChildProcess(module):
      names.update(name+'.'+call for call in childProcessCalls)
  for name, module in readItems(requireItemsPattern, ':', code)+readItems(importItemsPattern, ' as ', code):
    if isChildProcess(module):
      names.add(name)
  return names

##### origin of the called function
#return stdlib, third_party, user_defined, unknown, or none
def getCallTarget(callName, tree, context):
  schema, language = tree['schema'], tree['language']
  if callName == '':
    return 'none'

  owner = re.split(r'->|::|\.', callName, maxsplit=1)[0]
  isMethod = owner != callName
  if owner in context['importDict']:
    return context['importDict'][owner]
  if callName in context['functionNames'] or owner in context['functionNames']:
    return 'user_defined'

  #example: mysqli_ and array_ in PHP
  functionPrefixes = tuple(prefix for prefix in schema['stdlibPrefixes'] if prefix.endswith('_'))
  isStdlibCall = owner in schema['stdlibCalls'] or callName.lower().startswith(functionPrefixes)
  if not isMethod:
    return 'stdlib' if isStdlibCall else 'unknown'

  if owner.lower() in ['self', 'this', '$this']:
    return 'third_party' if callName.endswith(('.execute', '->execute')) else 'user_defined'
  if language in ['javascript', 'typescript'] and callName.endswith(javascriptStringMethods):
    return 'stdlib'
  if isStdlibCall or owner.lower() in schema['stdlibPrefixes']:
    return 'stdlib'
  return 'third_party' if context['importDict'] else 'unknown'

#remove the arguments of a chained call, example: db.query(sql).then becomes db.query
def getShortCallName(callName):
  match = re.search(r'([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)\s*\(', callName)
  return match.group(1) if match else callName.strip()
