import tree_sitter_go
import tree_sitter_javascript
import tree_sitter_php
import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language, Parser

import pkg.language.go as go
import pkg.language.javascript as javascript
import pkg.language.php as php
import pkg.language.python as python
from pkg.language.node import getAllNodes

#TypeScript has the same statement nodes as JavaScript
schemaDict = {
  'go': go.schema,
  'python': python.schema,
  'javascript': javascript.schema,
  'typescript': javascript.schema,
  'php': php.schema,
}

parserDict = {
  'go': Parser(Language(tree_sitter_go.language())),
  'python': Parser(Language(tree_sitter_python.language())),
  'javascript': Parser(Language(tree_sitter_javascript.language())),
  'typescript': Parser(Language(tree_sitter_typescript.language_typescript())),
  'php': Parser(Language(tree_sitter_php.language_php_only())),
  'phpFile': Parser(Language(tree_sitter_php.language_php())),
}

#a class method, an object method, or a function without name is not valid outside of its context
wrapperDict = {
  'javascript': [('class Dummy {', '}'), ('({', '})'), ('(', ')')],
  'typescript': [('class Dummy {', '}'), ('({', '})'), ('(', ')')],
  'php': [('class Dummy {', '}')],
}
classModifiers = ('private ', 'public ', 'protected ', 'readonly ', 'static ')

#return the root node and the total of lines added before the code
def parseCode(code, language):
  parser = parserDict[language]
  if language == 'php' and ('<?php' in code or '<?=' in code):
    return parse(parserDict['phpFile'], code), 0

  rootNode = parse(parser, code)
  if rootNode.has_error:
    for opening, closing in wrapperDict.get(language, []):
      wrappedNode = parse(parser, opening+'\n'+code+'\n'+closing)
      isMethod = language == 'typescript' and code.strip().startswith(classModifiers)
      if isMethod or (not wrappedNode.has_error and hasFunction(wrappedNode, language)):
        return wrappedNode, 1
  return rootNode, 0

def hasFunction(rootNode, language):
  return any(node.type in schemaDict[language]['functionTypes'] for node in getAllNodes(rootNode))

def parse(parser, code):
  return parser.parse(code.encode('utf-8', errors='replace')).root_node
