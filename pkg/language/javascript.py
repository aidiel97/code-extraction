from pkg.language.node import getFieldText, getInnerExpression

statementTypeDict = {
  'expression_statement': 'expr_stmt',
  'if_statement': 'if',
  'for_statement': 'for',
  'for_in_statement': 'for',
  'while_statement': 'while',
  'do_statement': 'do_while',
  'switch_statement': 'switch',
  'try_statement': 'try_catch',
  'throw_statement': 'throw_raise',
  'return_statement': 'return',
  'break_statement': 'break',
  'continue_statement': 'continue',
  'import_statement': 'import',
  'export_statement': 'export',
  'function_declaration': 'function_def',
  'variable_declaration': 'assign',
  'lexical_declaration': 'assign',
  'labeled_statement': 'label',
  'catch_clause': 'catch',
  'switch_case': 'switch_case',
  'switch_default': 'switch_case',
}

#no row for these nodes, their children belong to the parent statement
transparentTypes = ['else_clause', 'export_statement', 'finally_clause', 'statement_block', 'switch_body']

#(parent node, field name): block type
blockByFieldDict = {
  ('if_statement', 'consequence'): 'if_true_branch',
  ('if_statement', 'alternative'): 'if_false_branch',
  ('for_statement', 'body'): 'loop_body',
  ('for_in_statement', 'body'): 'loop_body',
  ('while_statement', 'body'): 'loop_body',
  ('do_statement', 'body'): 'loop_body',
  ('function_declaration', 'body'): 'function_body',
  ('try_statement', 'body'): 'try_body',
  ('try_statement', 'handler'): 'exception_handler',
  ('try_statement', 'finalizer'): 'finally_block',
}

#(parent node, child node): block type
blockByChildDict = {
  ('switch_body', 'switch_case'): 'switch_case',
  ('switch_body', 'switch_default'): 'switch_case',
}

sinkDict = {
  'is_process_exec': {'exact': [
        'child_process.exec', 'child_process.execSync', 'child_process.spawn', 'exec', 'execSync',
        'spawn'
      ]},
  'is_db_query': {'suffix': ['.query', '.raw']},
  'is_dynamic_eval': {'exact': ['Function', 'eval']},
  'is_deserialization': {'exact': ['JSON.parse']},
  'is_file_io': {'contains': ['fs.']},
  'is_network_call': {'exact': ['fetch', 'http.request'], 'contains': ['axios.']},
}

sanitizerCalls = {'exact': ['DOMPurify.sanitize', 'encodeURIComponent']}

stdlibPrefixes = [
  '_http_agent', '_http_client', '_http_common', '_http_incoming', '_http_outgoing', '_http_server',
  '_stream_duplex', '_stream_passthrough', '_stream_readable', '_stream_transform', '_stream_wrap',
  '_stream_writable', '_tls_common', '_tls_wrap', 'assert', 'async_hooks', 'buffer',
  'child_process', 'cluster', 'console', 'constants', 'crypto', 'dgram', 'diagnostics_channel',
  'dns', 'domain', 'events', 'fs', 'http', 'http2', 'https', 'inspector', 'module', 'net', 'os',
  'path', 'perf_hooks', 'process', 'punycode', 'querystring', 'readline', 'repl', 'stream',
  'string_decoder', 'sys', 'timers', 'tls', 'trace_events', 'tty', 'url', 'util', 'v8', 'vm',
  'wasi', 'worker_threads', 'zlib'
]

stdlibCalls = [
  'AbortController', 'AbortSignal', 'Array', 'Boolean', 'Buffer', 'Date', 'Error', 'Map', 'Math',
  'Number', 'Object', 'Promise', 'RegExp', 'Set', 'String', 'Symbol', 'URL', 'URLSearchParams',
  'WeakMap', 'WeakSet', 'WebAssembly', 'WebSocket', 'atob', 'btoa', 'clearImmediate',
  'clearInterval', 'clearTimeout', 'crypto', 'decodeURI', 'decodeURIComponent', 'encodeURI',
  'encodeURIComponent', 'eval', 'fetch', 'global', 'globalThis', 'isFinite', 'isNaN', 'navigator',
  'parseFloat', 'parseInt', 'performance', 'queueMicrotask', 'require', 'setImmediate',
  'setInterval', 'setTimeout', 'structuredClone'
]

def getCallName(node):
  return getFieldText(node, 'function') or getFieldText(node, 'constructor') #constructor is for new Foo()

def getDefinedVariables(node):
  if node.type in ['variable_declaration', 'lexical_declaration']:
    names = [child.child_by_field_name('name') for child in node.named_children if child.type == 'variable_declarator']
  else:
    inner = getInnerExpression(node)
    if inner is None or inner.type != 'assignment_expression':
      return []
    names = [inner.child_by_field_name('left')]
  return [name for name in names if name is not None and name.type == 'identifier']

def getStatementType(node):
  inner = getInnerExpression(node)
  innerTypeDict = {'assignment_expression': 'assign', 'call_expression': 'call_expr'}
  return innerTypeDict.get(inner.type, 'expr_stmt') if inner else statementTypeDict[node.type]

schema = {
  'functionTypes': [
    'function_declaration', 'method_definition', 'arrow_function', 'function_expression',
    'generator_function_declaration', 'generator_function',
  ],
  'containerTypes': ['statement_block'],
  'statementTypeDict': statementTypeDict,
  'transparentTypes': transparentTypes,
  'blockByFieldDict': blockByFieldDict,
  'blockByChildDict': blockByChildDict,
  'callTypes': ['call_expression', 'new_expression'],
  'variableType': 'identifier',
  'concatTypes': ['binary_expression', 'template_string'],
  'concatOperator': '+',
  'formatCalls': {},
  'sinkDict': sinkDict,
  'sanitizerCalls': sanitizerCalls,
  'stdlibPrefixes': stdlibPrefixes,
  'stdlibCalls': stdlibCalls,
  'getCallName': getCallName,
  'getDefinedVariables': getDefinedVariables,
  'getStatementType': getStatementType,
  'renderPatterns': ['.innerHTML'],
}
