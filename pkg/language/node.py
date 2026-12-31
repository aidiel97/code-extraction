#small functions to read tree-sitter nodes

def getNodeText(node):
  return node.text.decode('utf-8', errors='replace')

def getFieldText(node, field):
  child = node.child_by_field_name(field)
  return None if child is None else getNodeText(child)

def getSpan(node):
  return node.start_byte, node.end_byte

#the node and all of its descendants, parent first
#skipSpans contains the spans that are not visited
def getAllNodes(node, skipSpans=()):
  result = []
  stack = [node]
  while stack:
    current = stack.pop()
    if getSpan(current) in skipSpans:
      continue
    result.append(current)
    stack.extend(reversed(current.children))
  return result

def getRoot(node):
  while node.parent is not None:
    node = node.parent
  return node

#the only expression inside an expression_statement, or None
def getInnerExpression(node):
  if node.type != 'expression_statement' or node.named_child_count != 1:
    return None
  return node.named_children[0]

#match is a dictionary with a list of exact, suffix, or contains
def isCallMatch(name, match):
  return (
    name in match.get('exact', [])
    or name.endswith(tuple(match.get('suffix', [])))
    or any(text in name for text in match.get('contains', []))
  )

#the name of the called function is not a variable
def getCallNameSpans(calls):
  spans = set()
  for call in calls:
    function = call.child_by_field_name('function')
    if function is None:
      continue
    if function.type in ['identifier', 'name']:
      spans.add(getSpan(function))
      continue
    names = [function.child_by_field_name(field) for field in ['property', 'field', 'attribute', 'name']]
    spans.update(getSpan(name) for name in names if name is not None)
  return spans
