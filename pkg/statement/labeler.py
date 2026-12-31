import difflib

from helpers.utilities.text import normalizeSpace
from pkg.language.node import getAllNodes, getCallNameSpans, getNodeText, getSpan
from pkg.statement.tree import flattenStatements, getHeaderText

#"this" in JavaScript is not a variable node, so the same object in other languages is also ignored
selfNames = ['self', 'cls', '$this']

#source explains why the label is 1:
#changed = changed or deleted by the fix
#dependent = uses a variable of the code inserted by the fix
#nearest = the closest statement, because no statement uses the inserted code
def setLabel(statement, label, source):
  statement['label'] = label
  statement['labelSource'] = source
  for child in statement['children']:
    setLabel(child, label, source)

def labelTrees(vulnerableTree, fixedTree):
  for unit, fixedUnit in matchUnits(vulnerableTree['units'], fixedTree['units']):
    if fixedUnit is not None:
      labelStatements(unit['statements'], fixedUnit['statements'], vulnerableTree['schema'])
      continue
    for statement in unit['statements']:
      setLabel(statement, 1, 'changed') #the function is deleted by the fix

#pair the functions of both codes: same name and text, then same name, then the remaining order
def matchUnits(units, fixedUnits):
  getText = lambda unit: [normalizeSpace(getNodeText(statement['node'])) for statement in unit['statements']]
  getKeys = [lambda unit: (unit['name'], getText(unit)), lambda unit: unit['name']]
  pairs, units, fixedUnits = [], list(units), list(fixedUnits)
  for getKey in getKeys:
    fixedKeys = [getKey(unit) for unit in fixedUnits]
    for unit in list(units):
      if getKey(unit) in fixedKeys:
        i = fixedKeys.index(getKey(unit))
        fixedKeys.pop(i)
        pairs.append((unit, fixedUnits.pop(i)))
        units = [item for item in units if item is not unit]

  #only the names are different, so the functions are renamed
  isRenamed = len(units) == len(fixedUnits)
  return pairs+[(unit, fixedUnits[i] if isRenamed else None) for i, unit in enumerate(units)]

#compare the statements of the same level, parent is None for the first level
def labelStatements(vulnerableStatements, fixedStatements, schema, parent=None):
  vulnerableTexts = [normalizeSpace(getNodeText(statement['node'])) for statement in vulnerableStatements]
  fixedTexts = [normalizeSpace(getNodeText(statement['node'])) for statement in fixedStatements]
  changes = difflib.SequenceMatcher(None, vulnerableTexts, fixedTexts).get_opcodes()
  inserted = [i for tag, _, _, start, end in changes if tag == 'insert' for i in range(start, end)]

  for tag, start, end, fixedStart, fixedEnd in changes:
    isSameTotal = end-start == fixedEnd-fixedStart
    for i in range(start, end):
      statement = vulnerableStatements[i]
      moved = [j for j in inserted if fixedTexts[j] == vulnerableTexts[i]] if tag == 'delete' else []
      if tag == 'equal':
        pairStatement(statement, fixedStatements[fixedStart+i-start], schema)
      elif moved:
        #only moved, each inserted statement can only be used once
        inserted.remove(moved[0])
        pairStatement(statement, fixedStatements[moved[0]], schema)
      elif tag == 'replace' and isSameTotal and statement['type'] == fixedStatements[fixedStart+i-start]['type']:
        compareStatement(statement, fixedStatements[fixedStart+i-start], schema)
      else:
        setLabel(statement, 1, 'changed')

  #the moved statements are already removed from inserted
  for tag, start, _, fixedStart, fixedEnd in changes:
    newStatements = [fixedStatements[i] for i in range(fixedStart, fixedEnd) if tag == 'insert' and i in inserted]
    if newStatements:
      labelInsertion(newStatements, vulnerableStatements, start, schema, parent)

#the same statement in both codes only needs one row
def pairStatement(statement, fixedStatement, schema):
  setLabel(statement, 0, 'none')
  statement['fixedStatement'] = fixedStatement
  fixedStatement['isShared'] = True
  labelStatements(statement['children'], fixedStatement['children'], schema, statement)

#the header and the children are compared separately, so an unchanged child keeps label 0
def compareStatement(statement, fixedStatement, schema):
  isSameHeader = normalizeSpace(getHeaderText(statement)) == normalizeSpace(getHeaderText(fixedStatement))
  statement['label'] = 0 if isSameHeader else 1
  statement['labelSource'] = 'none' if isSameHeader else 'changed'
  labelStatements(statement['children'], fixedStatement['children'], schema, statement)

#inserted code does not exist in the vulnerable code, so the label is given to the statements that need it
def labelInsertion(inserted, statements, position, schema, parent):
  variables = set().union(*[getVariables(statement['node'], schema) for statement in inserted])
  nextStatements = flattenStatements(statements[position:])
  source = 'dependent'
  targets = [statement for statement in nextStatements if variables & getHeaderVariables(statement, schema)]
  if len(targets) == 0:
    source = 'nearest'
    previous = statements[position-1] if position > 0 else parent
    targets = nextStatements[:1] or ([previous] if previous else [])

  for statement in targets:
    if statement['label'] == 0:
      statement['label'] = 1
      statement['labelSource'] = source

#variables of the child statements belong to the child
def getHeaderVariables(statement, schema):
  return getVariables(statement['node'], schema, {getSpan(child['node']) for child in statement['children']})

def getVariables(node, schema, skipSpans=()):
  nodes = getAllNodes(node, skipSpans)
  callNameSpans = getCallNameSpans([item for item in nodes if item.type in schema['callTypes']])
  return {
    getNodeText(item) for item in nodes
    if item.type == schema['variableType'] and getSpan(item) not in callNameSpans
  } - set(selfNames)
