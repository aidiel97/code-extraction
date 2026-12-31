from collections import Counter

from helpers.common.globalConfig import CLEAN_DATASETS, MAX_ROWS, TOTAL_PROCESS
from helpers.utilities.dataLoader import loadParts
from helpers.utilities.parallel import runParallel
from helpers.utilities.watcher import watcherStart, watcherEnd
from pkg.feature.handler import extractPart
from pkg.feature.output import appendFiles, finishFiles, startFiles
from pkg.feature.summary import getSummary, recordSummary
from pkg.source.domain import getDataFiles, getSources

PART_SIZE = 100

#one dataset produces one file
def extractSource(source):
  name = source['name']
  files = getDataFiles(source)
  ctx = 'Feature Extraction - '+name
  start = watcherStart(ctx)

  summary, skipped, savedPairs, savedContents = Counter(), Counter(), set(), set()
  startFiles(name)
  parts = ((part_df, name) for part_df in loadParts(files, PART_SIZE, MAX_ROWS))
  for totalRows, statement_df, code_df, partSkipped in runParallel(extractPart, parts, TOTAL_PROCESS):
    summary['input rows'] += totalRows
    skipped.update(partSkipped)
    if len(code_df) > 0:
      #the same code can also appear in another part
      isSaved = code_df['pair_id'].isin(savedPairs)
      skipped['duplicate input'] += code_df.loc[isSaved, 'pair_id'].nunique()
      code_df = code_df[~isSaved]
      statement_df = statement_df[~statement_df['pair_id'].isin(savedPairs)]
      savedPairs.update(code_df['pair_id'])

      if name.lower() in CLEAN_DATASETS:
        #only the first pair with the same codes is saved
        pair_df = code_df.drop_duplicates('pair_id')
        isRepeated = pair_df['content_id'].isin(savedContents) | pair_df['content_id'].duplicated()
        repeatedPairs = pair_df.loc[isRepeated, 'pair_id']
        skipped['repeated code'] += len(repeatedPairs)
        code_df = code_df[~code_df['pair_id'].isin(repeatedPairs)]
        statement_df = statement_df[~statement_df['pair_id'].isin(repeatedPairs)]
        savedContents.update(pair_df['content_id'])

      appendFiles(name, statement_df, code_df)
      summary.update(getSummary(statement_df, code_df))
    print('\r'+str(summary['input rows'])+' rows processed, '+str(summary['statements'])+' statements', end='', flush=True)

  filePath = finishFiles(name)
  summary.update({'skipped, '+reason: total for reason, total in skipped.items()})
  recordSummary(name, +summary)
  print('\nResult: '+filePath)
  watcherEnd(ctx, start, True)

def extractAllSources():
  ctx = 'Feature Extraction - All Datasets'
  start = watcherStart(ctx)
  failed = []
  for source in getSources():
    try:
      extractSource(source)
    except Exception as e: #the other datasets can still be extracted
      print('\n'+source['name']+' failed: '+str(e))
      failed.append(source['name'])
  watcherEnd(ctx, start)
  if failed:
    raise RuntimeError('Not extracted: '+', '.join(failed))
