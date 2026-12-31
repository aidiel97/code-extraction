from pkg.language.node import getFieldText, getInnerExpression

statementTypeDict = {
  'expression_statement': 'expr_stmt',
  'if_statement': 'if',
  'else_if_clause': 'if',
  'foreach_statement': 'for',
  'for_statement': 'for',
  'while_statement': 'while',
  'do_statement': 'do_while',
  'switch_statement': 'switch',
  'try_statement': 'try_catch',
  'return_statement': 'return',
  'break_statement': 'break',
  'continue_statement': 'continue',
  'global_declaration': 'global_decl',
  'unset_statement': 'unset',
  'echo_statement': 'echo',
  'goto_statement': 'goto',
  'function_definition': 'function_def',
  'const_declaration': 'assign',
  'catch_clause': 'catch',
  'case_statement': 'switch_case',
  'default_statement': 'switch_case',
}

#no row for these nodes, their children belong to the parent statement
transparentTypes = ['compound_statement', 'else_clause', 'finally_clause', 'namespace_definition', 'switch_block']

#(parent node, field name): block type
blockByFieldDict = {
  ('if_statement', 'body'): 'if_true_branch',
  ('if_statement', 'alternative'): 'if_false_branch',
  ('else_if_clause', 'body'): 'if_true_branch',
  ('else_if_clause', 'alternative'): 'if_false_branch',
  ('foreach_statement', 'body'): 'loop_body',
  ('for_statement', 'body'): 'loop_body',
  ('while_statement', 'body'): 'loop_body',
  ('do_statement', 'body'): 'loop_body',
  ('function_definition', 'body'): 'function_body',
  ('try_statement', 'body'): 'try_body',
}

#(parent node, child node): block type
blockByChildDict = {
  ('try_statement', 'catch_clause'): 'exception_handler',
  ('try_statement', 'finally_clause'): 'finally_block',
  ('switch_block', 'case_statement'): 'switch_case',
  ('switch_block', 'default_statement'): 'switch_case',
}

sinkDict = {
  'is_process_exec': {'exact': ['exec', 'passthru', 'shell_exec', 'system']},
  'is_db_query': {'exact': ['DB::delete', 'DB::insert', 'DB::update', 'mysqli_query'], 'suffix': ['->exec', '->query'], 'contains': ['DB::query']},
  'is_dynamic_eval': {'exact': ['create_function', 'eval']},
  'is_deserialization': {'exact': ['unserialize']},
  'is_file_io': {'exact': ['file_get_contents', 'fopen', 'unlink']},
  'is_network_call': {'exact': ['curl_exec']},
}

sanitizerCalls = {'exact': ['filter_var', 'htmlentities', 'htmlspecialchars', 'mysqli_real_escape_string']}

formatCalls = {'exact': ['sprintf', 'vsprintf']}

stdlibPrefixes = ['array_', 'curl_', 'file_', 'json_', 'mb_', 'mysqli_', 'preg_', 'str_']

stdlibCalls = [
  '__', 'addslashes', 'array_filter', 'array_key_exists', 'array_map', 'array_merge', 'array_pop',
  'array_push', 'array_shift', 'array_slice', 'array_unique', 'array_values', 'base64_decode',
  'base64_encode', 'basename', 'chdir', 'chmod', 'class_exists', 'count', 'crc32', 'curl_exec',
  'date', 'define', 'defined', 'dirname', 'empty', 'error_reporting', 'exec', 'explode',
  'extension_loaded', 'file_exists', 'file_get_contents', 'file_put_contents', 'filter_var',
  'floor', 'fopen', 'fread', 'fwrite', 'get_class', 'gettype', 'header', 'header_remove',
  'htmlentities', 'htmlspecialchars', 'implode', 'in_array', 'intval', 'is_array', 'is_bool',
  'is_callable', 'is_dir', 'is_file', 'is_int', 'is_null', 'is_numeric', 'is_string', 'isset',
  'json_decode', 'json_encode', 'ltrim', 'md5', 'mkdir', 'mysql_real_escape_string',
  'number_format', 'openssl_decrypt', 'openssl_encrypt', 'ord', 'parse_url', 'passthru', 'pathinfo',
  'php_uname', 'preg_match', 'preg_match_all', 'preg_replace', 'print_r', 'rawurldecode',
  'rawurlencode', 'realpath', 'rename', 'rmdir', 'rtrim', 'serialize', 'session_destroy',
  'session_start', 'setcookie', 'shell_exec', 'sprintf', 'str_replace', 'strlen', 'strpos',
  'strtolower', 'strtoupper', 'substr', 'system', 'time', 'trim', 'unlink', 'unserialize', 'unset',
  'urldecode', 'urlencode', 'var_dump', 'var_export'
]

callTypes = ['function_call_expression', 'member_call_expression', 'scoped_call_expression']

#$object->method() and Class::method() do not have a complete name in one node
def getCallName(node):
  if node.type == 'function_call_expression':
    return getFieldText(node, 'function')
  owner, separator = ('object', '->') if node.type == 'member_call_expression' else ('scope', '::')
  ownerName, name = getFieldText(node, owner), getFieldText(node, 'name')
  return None if ownerName is None or name is None else ownerName+separator+name

def getDefinedVariables(node):
  inner = getInnerExpression(node)
  if inner is None or inner.type != 'assignment_expression':
    return []
  left = inner.child_by_field_name('left')
  if left is None:
    return []
  return [left] if left.type == 'variable_name' else [child for child in left.named_children if child.type == 'variable_name']

def getStatementType(node):
  inner = getInnerExpression(node)
  innerTypeDict = {'assignment_expression': 'assign', 'throw_expression': 'throw_raise', **dict.fromkeys(callTypes, 'call_expr')}
  return innerTypeDict.get(inner.type, 'expr_stmt') if inner else statementTypeDict[node.type]

schema = {
  'functionTypes': ['function_definition', 'method_declaration', 'anonymous_function'],
  'containerTypes': ['compound_statement'],
  'statementTypeDict': statementTypeDict,
  'transparentTypes': transparentTypes,
  'blockByFieldDict': blockByFieldDict,
  'blockByChildDict': blockByChildDict,
  'callTypes': callTypes,
  'variableType': 'variable_name',
  'concatTypes': ['binary_expression', 'encapsed_string'],
  'concatOperator': '.',
  'formatCalls': formatCalls,
  'sinkDict': sinkDict,
  'sanitizerCalls': sanitizerCalls,
  'stdlibPrefixes': stdlibPrefixes,
  'stdlibCalls': stdlibCalls,
  'getCallName': getCallName,
  'getDefinedVariables': getDefinedVariables,
  'getStatementType': getStatementType,
}
