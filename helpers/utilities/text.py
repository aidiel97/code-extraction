import re

import pandas as pd

#empty cells are read as NaN by pandas
def getText(value):
  if value is None or (not isinstance(value, (list, tuple)) and pd.isna(value)):
    return ''
  text = str(value)
  return '' if text.strip().lower() == 'nan' else text

def normalizeSpace(text):
  return re.sub(r'\s+', ' ', text).strip()
