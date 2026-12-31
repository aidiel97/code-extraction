import re

from pkg.language.domain import parseCode, schemaDict
from pkg.language.node import getAllNodes, getFieldText, getNodeText, getSpan

commentTypes = ['comment', 'line_comment', 'block_comment', 'shebang']

#PHP fragments that are not statements: jQuery code and license text
jqueryPattern = re.compile(r'\$\(\s*[\'"]#|\.val\(\s*\)')
licenseWords = ['laumaillé', 'laumaille', 'merchantability', 'permission is hereby granted']

#a unit is one function, or the code outside of functions, and it contains a list of statements
#codeId is the prefix of the statement id
#unknownNodes is a Counter of nodes that are skipped because they are not in the schema
def buildStatementTree(code, language, codeId, unknownNodes):
  schema = schemaDict[language]
  rootNode, lineOffset = parseCode(code, language)
  tree = {
    'schema': schema,
    'language': language,
    'rootNode': rootNode,
    'lineOffset': lineOffset,
    'parseStatus': 'failed' if rootNode.has_error else 'ok',
    'codeId': codeId,
    'totalId': 0,
    'unknownNodes': unknownNodes,
  }
  #a wrapped code only contains functions
  topLevel = getStatements(rootNode, None, 0, 'top_level', tree) if lineOffset == 0 else []
  units = [createUnit(None, topLevel)]
  capturedSpans = getFunctionSpans(units[0], schema)
  for node in getAllNodes(rootNode):
    #a function defined inside another function can already be one of its statements
    if node.type in schema['functionTypes'] and getSpan(node) not in capturedSpans:
      units.append(createUnit(node, getFunctionStatements(node, tree)))
      capturedSpans.update(getFunctionSpans(units[-1], schema))
  tree['units'] = [unit for unit in units if unit['statements']]
  return tree

def createUnit(node, statements):
  name = '<top_level>' if node is None else getFieldText(node, 'name') or '<anonymous>'
  return {'name': name, 'node': node, 'statements': statements}

def getFunctionSpans(unit, schema):
  nodes = [statement['node'] for statement in flattenStatements(unit['statements'])]
  return {getSpan(node) for node in nodes if node.type in schema['functionTypes']}

def getFunctionStatements(node, tree):
  body = node.child_by_field_name('body')
  if body is None:
    return []
  if isDecorated(node.parent):
    statement = createStatement(node.parent, None, 0, 'function_body', tree)
    statement['children'] = getStatements(body, statement['id'], 1, 'function_body', tree)
    return [statement]
  return getStatements(body, None, 0, 'function_body', tree)

def isDecorated(node):
  return node is not None and node.type == 'decorated_definition'

#functions outside of any statement have their own unit
def isFunctionUnit(node, schema):
  if isDecorated(node):
    node = node.child_by_field_name('definition') or node
  return node.type in schema['functionTypes']

def createStatement(node, parentId, depth, blockType, tree):
  tree['totalId'] += 1
  lineStart = node.start_point[0]+1-tree['lineOffset']
  lineEnd = node.end_point[0]+1-tree['lineOffset']
  return {
    'node': node,
    'id': tree['codeId']+'-'+str(tree['totalId']),
    'parentId': parentId,
    'depth': depth,
    'type': tree['schema']['getStatementType'](node),
    'blockType': blockType,
    'lineStart': lineStart,
    'lineEnd': lineEnd,
    'children': [],
    'label': 0,
    'labelSource': 'none',
    'fixedStatement': None, #the same statement in the fixed code
    'isShared': False,
  }

#find the statements inside a node, including the nested statements
def getStatements(container, parentId, depth, blockType, tree):
  schema = tree['schema']
  result = []
  for i, node in enumerate(container.children):
    if not node.is_named or node.type in commentTypes:
      continue
    if blockType == 'top_level' and parentId is None and isFunctionUnit(node, schema):
      continue

    field = container.field_name_for_child(i)
    childBlockType = (
      schema['blockByFieldDict'].get((container.type, field))
      or schema['blockByChildDict'].get((container.type, node.type))
      or blockType
    )
    if node.type in schema['transparentTypes']:
      result.extend(getStatements(node, parentId, depth, childBlockType, tree))
    elif node.type in schema['statementTypeDict']:
      #"case <-channel" is part of the case, not a statement
      isCaseHead = container.type == 'communication_case' and field == 'communication' and node.type == 'receive_statement'
      if isCaseHead or isNotCode(node, tree['language']):
        continue
      statement = createStatement(node, parentId, depth, childBlockType, tree)
      statement['children'] = getStatements(node, statement['id'], depth+1, childBlockType, tree)
      result.append(statement)
    elif container.type in schema['containerTypes'] or container == tree['rootNode']:
      tree['unknownNodes'][tree['language']+' '+node.type] += 1
  return result

def isNotCode(node, language):
  if language != 'php':
    return False
  text = getNodeText(node).lower()
  return (
    jqueryPattern.search(text) is not None
    or node.type == 'expression_statement' and any(word in text for word in licenseWords)
  )

#all statements in one list, parent first
def flattenStatements(statements):
  result = []
  for statement in statements:
    result.append(statement)
    result.extend(flattenStatements(statement['children']))
  return result

#text of the statement without its child statements, example: only the condition of an if
def getHeaderText(statement):
  node = statement['node']
  source, pieces, position = node.text, [], 0
  for child in statement['children']:
    pieces.append(source[position:child['node'].start_byte-node.start_byte])
    position = child['node'].end_byte-node.start_byte
  return b''.join(pieces+[source[position:]]).decode('utf-8', errors='replace')
