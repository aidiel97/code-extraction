from pkg.language.node import getAllNodes, getNodeText, getSpan
from pkg.statement.labeler import getHeaderVariables, selfNames
from pkg.statement.tree import flattenStatements

checkTypes = ['if', 'while', 'switch']
operatorTypes = [
  'binary_expression', 'binary_operator', 'boolean_operator', 'comparison_operator', 'not_operator',
  'unary_expression', 'unary_operator', 'unary_op_expression', 'augmented_assignment',
  'augmented_assignment_expression', 'update_expression',
]
stringTypes = ['string', 'template_string', 'encapsed_string', 'interpreted_string_literal', 'raw_string_literal', 'heredoc']
numberTypes = ['int_literal', 'float_literal', 'imaginary_literal', 'integer', 'float', 'number']

#features that describe the position and the surroundings of every statement in one function
#return a dictionary with the statement id as the key
def getContextFeatures(unit, schema):
  statements = flattenStatements(unit['statements'])
  variables = [getHeaderVariables(statement, schema) for statement in statements]
  #one bit for each statement, this is much faster than comparing every pair in a long function
  maskDict = {}
  for i, names in enumerate(variables):
    for name in names:
      maskDict[name] = maskDict.get(name, 0) | 1 << i
  checkMask = sum(1 << i for i, statement in enumerate(statements) if statement['type'] in checkTypes)
  parameters = getParameters(unit['node'], schema)

  result = {}
  for i, statement in enumerate(statements):
    related = 0
    for name in variables[i]:
      related |= maskDict[name]
    before = related & ((1 << i)-1)
    result[statement['id']] = {
      'num_statements_before': i,
      'num_statements_after': len(statements)-i-1,
      'relative_position': round(i/(len(statements)-1), 4) if len(statements) > 1 else 0.0,
      'num_prior_uses': before.bit_count(),
      'num_later_uses': (related >> i+1).bit_count(),
      'num_prior_checks': (before & checkMask).bit_count(),
      'uses_parameter': len(variables[i] & parameters) > 0,
      'is_top_level': unit['node'] is None,
      'function_num_statements': len(statements),
      'function_num_parameters': len(parameters),
    }
  addNeighbors(unit['statements'], 'none', result)
  return result

#neighbors are the statements in the same block
def addNeighbors(siblings, parentType, result):
  for i, statement in enumerate(siblings):
    result[statement['id']].update({
      'has_previous_statement': i > 0,
      'has_next_statement': i < len(siblings)-1,
      'previous_statement_type': siblings[i-1]['type'] if i > 0 else 'none',
      'next_statement_type': siblings[i+1]['type'] if i < len(siblings)-1 else 'none',
      'parent_statement_type': parentType,
      'num_siblings': len(siblings)-1,
      'num_descendants': len(flattenStatements(statement['children'])),
    })
    addNeighbors(statement['children'], statement['type'], result)

def getParameters(function, schema):
  if function is None:
    return set()
  #an arrow function with one parameter does not have parentheses
  node = function.child_by_field_name('parameters') or function.child_by_field_name('parameter')
  if node is None:
    return set()
  skipSpans = set()
  for item in getAllNodes(node):
    skipped = [item.child_by_field_name(field) for field in ['type', 'value', 'default_value']]
    skipSpans.update(getSpan(child) for child in skipped if child is not None)
  names = {getNodeText(item) for item in getAllNodes(node, skipSpans) if item.type == schema['variableType']}
  return names-set(selfNames)

def getExpressionFeatures(statement):
  nodeTypes = [node.type for node in statement['localNodes'] if node.is_named]
  arguments = [call.child_by_field_name('arguments') for call in statement['calls']]
  return {
    'num_arguments': sum(node.named_child_count for node in arguments if node is not None),
    'num_operators': sum(nodeType in operatorTypes for nodeType in nodeTypes),
    'num_string_literals': sum(nodeType in stringTypes for nodeType in nodeTypes),
    'num_number_literals': sum(nodeType in numberTypes for nodeType in nodeTypes),
  }
