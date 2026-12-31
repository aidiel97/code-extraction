import os
from collections import Counter
from datetime import datetime

import pandas as pd

from helpers.common.globalConfig import OUT_DIR

SUMMARY_FILE = OUT_DIR+'extraction_summary.csv'

#totals of one part, the totals of all parts can be added together
def getSummary(statement_df, code_df):
  label1_df = statement_df[statement_df['label'] == 1]
  pairLabel = statement_df[statement_df['has_fix']].groupby('pair_id')['label'].max()
  textLabel = statement_df.groupby(['pair_id', 'text_hash'])['label'].nunique()
  return Counter({
    'codes': len(code_df),
    'codes with parse error': int((code_df['parse_status'] == 'failed').sum()),
    **getTotal(code_df.drop_duplicates('pair_id'), 'language'),
    'pairs with fix': len(pairLabel),
    'pairs with fix without label 1': int((pairLabel == 0).sum()),
    'texts with both labels in one pair': int((textLabel > 1).sum()),
    'statements': len(statement_df),
    **getTotal(statement_df, 'origin'),
    'label 1': len(label1_df),
    **getTotal(label1_df, 'label_source'),
  })

def getTotal(df, column):
  return {column+' '+value: int(total) for value, total in df[column].value_counts().items()}

#show the result of one dataset, and save it as documentation of the activity
def recordSummary(name, summary):
  summary = dict(sorted(summary.items()))
  print('')
  for item, total in summary.items():
    if 'unknown node' not in item: #too many for the screen, they are only saved to the file
      print((item+' ').ljust(50, '.')+' '+str(total))

  summary_df = pd.DataFrame({
    'time': datetime.now().isoformat(sep=' ', timespec='seconds'),
    'dataset': name, 'item': list(summary.keys()), 'total': list(summary.values())})
  summary_df.to_csv(SUMMARY_FILE, mode='a', index=False, header=not os.path.exists(SUMMARY_FILE), lineterminator='\n')
