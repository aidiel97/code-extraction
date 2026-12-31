import re

from pkg.language.node import getFieldText

statementTypeDict = {
  'short_var_declaration': 'assign',
  'assignment_statement': 'assign',
  'var_declaration': 'assign',
  'const_declaration': 'assign',
  'inc_statement': 'assign',
  'dec_statement': 'assign',
  'expression_statement': 'call_expr',
  'return_statement': 'return',
  'if_statement': 'if',
  'for_statement': 'for',
  'expression_switch_statement': 'switch',
  'type_switch_statement': 'switch',
  'select_statement': 'switch',
  'go_statement': 'go_routine',
  'defer_statement': 'defer',
  'break_statement': 'break',
  'continue_statement': 'continue',
  'labeled_statement': 'label',
  'fallthrough_statement': 'fallthrough',
  'send_statement': 'send',
  'goto_statement': 'goto',
  'receive_statement': 'receive',
  'expression_case': 'switch_case',
  'default_case': 'switch_case',
  'type_case': 'switch_case',
}

#no row for these nodes, their children belong to the parent statement
transparentTypes = ['block', 'communication_case', 'statement_list']

#(parent node, field name): block type
blockByFieldDict = {
  ('if_statement', 'consequence'): 'if_true_branch',
  ('if_statement', 'alternative'): 'if_false_branch',
  ('for_statement', 'body'): 'loop_body',
  ('function_declaration', 'body'): 'function_body',
  ('method_declaration', 'body'): 'function_body',
  ('func_literal', 'body'): 'function_body',
}

#(parent node, child node): block type
blockByChildDict = {
  ('expression_switch_statement', 'expression_case'): 'switch_case',
  ('expression_switch_statement', 'default_case'): 'switch_case',
  ('type_switch_statement', 'type_case'): 'switch_case',
  ('type_switch_statement', 'default_case'): 'switch_case',
  ('select_statement', 'communication_case'): 'switch_case',
}

sinkDict = {
  'is_process_exec': {'exact': ['exec.Command', 'exec.CommandContext']},
  'is_db_query': {'suffix': ['.Exec', '.Query', '.QueryRow', '.Raw']},
  'is_deserialization': {'exact': ['json.Unmarshal'], 'contains': ['gob.']},
  'is_file_io': {'exact': ['os.Open', 'os.ReadFile', 'os.Remove'], 'contains': ['ioutil.']},
  'is_network_call': {'exact': ['http.Get', 'http.NewRequest', 'http.Post']},
  'is_output_render': {'exact': ['template.HTML']},
}

sanitizerCalls = {'exact': ['html.EscapeString', 'template.HTMLEscapeString', 'template.JSEscapeString']}

formatCalls = {'exact': ['fmt.Errorf', 'fmt.Sprint', 'fmt.Sprintf', 'fmt.Sprintln']}

stdlibPrefixes = [
  'bytes', 'context', 'encoding', 'errors', 'exec', 'filepath', 'fmt', 'gob', 'http', 'io',
  'ioutil', 'json', 'log', 'net', 'os', 'path', 'reflect', 'regexp', 'sort', 'sql', 'strconv',
  'strings', 'sync', 'time'
]

stdlibCalls = [
  'append', 'cap', 'clear', 'close', 'complex', 'copy', 'delete', 'imag', 'len', 'make', 'max',
  'min', 'new', 'panic', 'print', 'println', 'real', 'recover'
]

def getCallName(node):
  return getFieldText(node, 'function')

def getDefinedVariables(node):
  if node.type in ['short_var_declaration', 'assignment_statement']:
    left = node.child_by_field_name('left')
    return [] if left is None else [child for child in left.named_children if child.type == 'identifier']
  if node.type == 'var_declaration':
    names = [spec.child_by_field_name('name') for spec in node.named_children if spec.type == 'var_spec']
    return [name for name in names if name is not None]
  return []

def getStatementType(node):
  return statementTypeDict[node.type]

#Go has no try/catch, so "if err != nil" is treated as the error handler
def isErrorCondition(node):
  return (
    node.type == 'binary_expression'
    and getFieldText(node, 'operator') == '!='
    and getFieldText(node, 'right') == 'nil'
    and re.search(r'(?i)\berr\w*$', getFieldText(node, 'left') or '') is not None
  )

schema = {
  'functionTypes': ['function_declaration', 'method_declaration', 'func_literal'],
  'containerTypes': ['statement_list'],
  'statementTypeDict': statementTypeDict,
  'transparentTypes': transparentTypes,
  'blockByFieldDict': blockByFieldDict,
  'blockByChildDict': blockByChildDict,
  'callTypes': ['call_expression'],
  'variableType': 'identifier',
  'concatTypes': ['binary_expression'],
  'concatOperator': '+',
  'formatCalls': formatCalls,
  'sinkDict': sinkDict,
  'sanitizerCalls': sanitizerCalls,
  'stdlibPrefixes': stdlibPrefixes,
  'stdlibCalls': stdlibCalls,
  'getCallName': getCallName,
  'getDefinedVariables': getDefinedVariables,
  'getStatementType': getStatementType,
  'isErrorCondition': isErrorCondition,
}
