from pkg.language.node import isCallMatch

#ancestors are ordered from the closest parent
def getGuardFeatures(statement, ancestors, schema):
  chain = [statement]+ancestors
  return {
    'guard_count': sum(parent['type'] == 'if' for parent in ancestors),
    'inside_error_handler': any(
      child['blockType'] == 'exception_handler' or isInErrorCondition(child, parent, schema)
      for child, parent in zip(chain, ancestors)),
    'is_error_handling_statement': len(ancestors) > 0 and isErrorHandling(statement, ancestors[0], schema),
    'sanitization_call_detected': any(
      isCallMatch(name, schema['sanitizerCalls']) for item in chain for name in item['callNames']),
  }

def isInErrorCondition(child, parent, schema):
  if 'isErrorCondition' not in schema or child['blockType'] != 'if_true_branch' or parent['type'] != 'if':
    return False
  condition = parent['node'].child_by_field_name('condition')
  return condition is not None and schema['isErrorCondition'](condition)

#only the catch and the statements directly inside it
def isErrorHandling(statement, parent, schema):
  if isInErrorCondition(statement, parent, schema):
    return True
  return statement['blockType'] == 'exception_handler' and (
    parent['type'] == 'catch' or (statement['type'] == 'catch' and parent['type'] == 'try_catch'))
