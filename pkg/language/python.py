import builtins
import sys

from pkg.language.node import getFieldText, getInnerExpression

statementTypeDict = {
  'expression_statement': 'expr_stmt',
  'if_statement': 'if',
  'elif_clause': 'if',
  'for_statement': 'for',
  'while_statement': 'while',
  'try_statement': 'try_catch',
  'with_statement': 'with',
  'return_statement': 'return',
  'raise_statement': 'throw_raise',
  'import_statement': 'import',
  'import_from_statement': 'import',
  'future_import_statement': 'import',
  'break_statement': 'break',
  'continue_statement': 'continue',
  'pass_statement': 'pass',
  'global_statement': 'global',
  'nonlocal_statement': 'nonlocal',
  'assert_statement': 'assert',
  'delete_statement': 'delete',
  'function_definition': 'function_def',
  'decorated_definition': 'decorated_def',
  'except_clause': 'catch',
}

#no row for these nodes, their children belong to the parent statement
transparentTypes = ['block', 'class_definition', 'else_clause', 'finally_clause']

#(parent node, field name): block type
blockByFieldDict = {
  ('if_statement', 'consequence'): 'if_true_branch',
  ('if_statement', 'alternative'): 'if_false_branch',
  ('elif_clause', 'consequence'): 'if_true_branch',
  ('elif_clause', 'alternative'): 'if_false_branch',
  ('for_statement', 'body'): 'loop_body',
  ('while_statement', 'body'): 'loop_body',
  ('with_statement', 'body'): 'with_body',
  ('function_definition', 'body'): 'function_body',
  ('try_statement', 'body'): 'try_body',
}

#(parent node, child node): block type
blockByChildDict = {
  ('try_statement', 'except_clause'): 'exception_handler',
  ('try_statement', 'else_clause'): 'try_else_branch',
  ('try_statement', 'finally_clause'): 'finally_block',
  ('for_statement', 'else_clause'): 'loop_else_branch',
  ('while_statement', 'else_clause'): 'loop_else_branch',
}

sinkDict = {
  'is_process_exec': {'exact': ['os.system', 'subprocess.Popen', 'subprocess.call', 'subprocess.run']},
  'is_db_query': {'suffix': ['.execute', '.raw']},
  'is_dynamic_eval': {'exact': ['eval', 'exec']},
  'is_deserialization': {'exact': ['pickle.loads', 'yaml.load']},
  'is_file_io': {'exact': ['open', 'os.remove', 'os.unlink']},
  'is_network_call': {'contains': ['requests.', 'urllib.']},
  'is_output_render': {'exact': ['render_template_string']},
}

sanitizerCalls = {'exact': ['bleach.clean', 'shlex.quote']}

formatCalls = {'suffix': ['.format']}

stdlibPrefixes = [name.lower() for name in sys.stdlib_module_names]
stdlibCalls = dir(builtins)

def getCallName(node):
  return getFieldText(node, 'function')

def getDefinedVariables(node):
  inner = getInnerExpression(node)
  if inner is None or inner.type not in ['assignment', 'augmented_assignment']:
    return []
  left = inner.child_by_field_name('left')
  if left is None:
    return []
  return [left] if left.type == 'identifier' else [child for child in left.named_children if child.type == 'identifier']

def getStatementType(node):
  inner = getInnerExpression(node)
  innerTypeDict = {'assignment': 'assign', 'augmented_assignment': 'assign', 'call': 'call_expr'}
  return innerTypeDict.get(inner.type, 'expr_stmt') if inner else statementTypeDict[node.type]

schema = {
  'functionTypes': ['function_definition'],
  'containerTypes': ['block'],
  'statementTypeDict': statementTypeDict,
  'transparentTypes': transparentTypes,
  'blockByFieldDict': blockByFieldDict,
  'blockByChildDict': blockByChildDict,
  'callTypes': ['call'],
  'variableType': 'identifier',
  'concatTypes': ['binary_expression', 'binary_operator', 'interpolation'],
  'concatOperator': '+',
  'formatCalls': formatCalls,
  'sinkDict': sinkDict,
  'sanitizerCalls': sanitizerCalls,
  'stdlibPrefixes': stdlibPrefixes,
  'stdlibCalls': stdlibCalls,
  'getCallName': getCallName,
  'getDefinedVariables': getDefinedVariables,
  'getStatementType': getStatementType,
}
