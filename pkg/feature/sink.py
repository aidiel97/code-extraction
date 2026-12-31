import re

from pkg.language.node import getAllNodes, getFieldText, getNodeText, isCallMatch

stringTypes = [
  'string', 'string_literal', 'interpreted_string_literal', 'raw_string_literal', 'template_string', 'encapsed_string',
]
includeTypes = ['include_expression', 'include_once_expression', 'require_expression', 'require_once_expression']
sinkNames = [
  'is_process_exec', 'is_db_query', 'is_dynamic_eval', 'is_deserialization', 'is_file_io',
  'is_dynamic_include', 'is_network_call', 'is_output_render',
]

#these are heuristics from the call names, not a proof that the input reaches the sink
def getSinkFlags(statement, tree, context):
  schema, callNames = tree['schema'], statement['callNames']
  flags = dict.fromkeys(sinkNames, False)
  if tree['parseStatus'] == 'failed':
    return flags

  for flag, match in schema['sinkDict'].items():
    flags[flag] = any(isCallMatch(name, match) for name in callNames)
  if any(name in context['childProcessNames'] for name in callNames):
    flags['is_process_exec'] = True

  #output that is not a call: echo in PHP and element.innerHTML in JavaScript
  if statement['type'] == 'echo':
    escapeCalls = ['htmlspecialchars', 'htmlentities']
    flags['is_output_render'] = not any(re.split('->|::', name)[-1] in escapeCalls for name in callNames)
  if any(pattern in getNodeText(statement['node']) for pattern in schema.get('renderPatterns', [])):
    flags['is_output_render'] = 'DOMPurify.sanitize' not in callNames

  if tree['language'] == 'php':
    setPhpFlags(flags, statement)
  return flags

def setPhpFlags(flags, statement):
  localTypes = [node.type for node in statement['localNodes']]
  if any(nodeType in includeTypes for nodeType in localTypes):
    flags['is_file_io'] = True
    includes = [node for node in getAllNodes(statement['node']) if node.type in includeTypes]
    flags['is_dynamic_include'] = any(
      node.type in ['variable_name', 'superglobal_variable'] for include in includes for node in getAllNodes(include))
  if 'shell_command_expression' in localTypes:
    flags['is_process_exec'] = True

  for call in statement['calls']:
    if getFieldText(call, 'function') == 'file_get_contents':
      arguments = call.child_by_field_name('arguments')
      if arguments and arguments.named_children and re.search('https?://', getNodeText(arguments.named_children[0]), re.I):
        flags['is_network_call'] = True

def isConcatOrFormat(statement, tree):
  schema = tree['schema']
  if any(isCallMatch(name, schema['formatCalls']) for name in statement['callNames']):
    return True
  return any(
    isConcatNode(node, tree['language'], schema['concatOperator'])
    for node in statement['localNodes'] if node.type in schema['concatTypes'])

def isConcatNode(node, language, concatOperator):
  if node.type == 'template_string':
    return hasType(node, ['template_substitution'])
  if node.type not in ['binary_expression', 'binary_operator']:
    return True #a string with variables inside

  operator = getFieldText(node, 'operator')
  if operator == concatOperator:
    #+ is also used for numbers, so it needs a string
    return language == 'php' or hasType(node, stringTypes)
  if language == 'python' and operator == '%':
    left = node.child_by_field_name('left')
    return left is not None and hasType(left, ['string'])
  return False

def hasType(node, types):
  return any(child.type in types for child in getAllNodes(node))
