import hashlib

from pkg.feature.callTarget import getCallTarget, getCodeContext, getShortCallName
from pkg.feature.context import getContextFeatures, getExpressionFeatures
from pkg.feature.guard import getGuardFeatures
from pkg.feature.sink import getSinkFlags, isConcatOrFormat
from pkg.language.node import getAllNodes, getCallNameSpans, getNodeText, getSpan
from pkg.statement.tree import flattenStatements

compoundTypes = [
  'if', 'for', 'while', 'do_while', 'try_catch', 'switch', 'switch_case', 'catch', 'function_def', 'decorated_def', 'with',
]
cyclomaticTypes = ['if', 'for', 'while', 'do_while', 'switch_case', 'catch']
expressionTypes = ['call_expr', 'expr_stmt', 'assign', 'return', 'echo']
literalTypes = [
  'int_literal', 'float_literal', 'rune_literal', 'imaginary_literal', 'interpreted_string_literal',
  'raw_string_literal', 'true', 'false', 'nil', 'integer', 'float', 'string', 'boolean', 'null',
  'none', 'integer_literal', 'string_literal', 'number', 'regex', 'template_string', 'encapsed_string',
]

def getHash(text):
  return hashlib.sha256(text.encode('utf-8')).hexdigest()

#only uses the code itself, so it also works for a code without label or fixed version
#return one dictionary for each statement
def extractFeatures(tree):
  schema = tree['schema']
  context = getCodeContext(tree)
  result = []
  for unit in tree['units']:
    contextFeatures = getContextFeatures(unit, schema)
    statements = flattenStatements(unit['statements'])
    statementDict = {statement['id']: statement for statement in statements}
    for statement in statements:
      addLocalNodes(statement, schema)

    result.extend({
      **getLocation(statement, unit),
      **getTextFeatures(statement),
      'language': tree['language'],
      'nesting_depth': statement['depth'],
      'statement_type': statement['type'],
      'parent_block_type': statement['blockType'],
      'num_source_lines': statement['lineEnd']-statement['lineStart']+1,
      **getCallFeatures(statement, tree, context),
      **getSinkFlags(statement, tree, context),
      'uses_string_concat_or_format': isConcatOrFormat(statement, tree),
      **getVariableFeatures(statement, schema),
      **getExpressionFeatures(statement),
      **getGuardFeatures(statement, getAncestors(statement, statementDict), schema),
      'is_compound': statement['type'] in compoundTypes,
      'num_direct_children': len(statement['children']),
      'cyclomatic_contribution': int(statement['type'] in cyclomaticTypes),
      **contextFeatures[statement['id']],
    } for statement in statements)
  return result

def addLocalNodes(statement, schema):
  #nodes inside a child statement belong to the child
  childSpans = {getSpan(child['node']) for child in statement['children']}
  statement['localNodes'] = getAllNodes(statement['node'], childSpans)
  statement['calls'] = [node for node in statement['localNodes'] if node.type in schema['callTypes']]
  statement['callNames'] = [name for name in map(schema['getCallName'], statement['calls']) if name]

def getAncestors(statement, statementDict):
  ancestors = []
  while statement['parentId'] is not None:
    statement = statementDict[statement['parentId']]
    ancestors.append(statement)
  return ancestors

def getLocation(statement, unit):
  return {
    'statement_id': statement['id'],
    'parent_statement_id': statement['parentId'],
    'function_name': unit['name'],
    'line_start': statement['lineStart'],
    'line_end': statement['lineEnd'],
  }

def getTextFeatures(statement):
  text = getNodeText(statement['node'])
  return {
    'raw_text': text,
    'text_hash': getHash(text),
    'token_count': sum(node.child_count == 0 for node in getAllNodes(statement['node'])),
    'char_length': len(text),
  }

def getCallFeatures(statement, tree, context):
  #the first call is the outermost, because a parent node is visited before its children
  callName = tree['schema']['getCallName'](statement['calls'][0]) if statement['calls'] else ''
  callName = getShortCallName(callName or '')
  return {
    'num_calls': len(statement['calls']),
    'top_level_call_name': callName,
    'call_target_kind': getCallTarget(callName, tree, context),
  }

def getVariableFeatures(statement, schema):
  definedVariables = schema['getDefinedVariables'](statement['node'])
  excludedSpans = {getSpan(node) for node in definedVariables} | getCallNameSpans(statement['calls'])
  totalUsed = sum(
    node.type == schema['variableType'] and getSpan(node) not in excludedSpans for node in statement['localNodes'])

  hasValue = (
    len(statement['calls']) > 0
    or statement['type'] == 'assign'
    or any(node.type in literalTypes for node in statement['localNodes'])
  )
  return {
    'num_variables_defined': len(definedVariables),
    'num_variables_used': totalUsed,
    'uses_only_literals': totalUsed == 0 and statement['type'] in expressionTypes and hasValue,
  }
