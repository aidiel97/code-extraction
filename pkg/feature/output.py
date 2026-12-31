import os

import pandas as pd

from helpers.common.columns import codeFileColumns, featureFileColumns, infoFileColumns
from helpers.common.globalConfig import OUT_DIR
from helpers.utilities.dirManagement import checkDir

#every folder contains one file for each dataset
EXTRACTION_DIR = OUT_DIR+'extraction/'
INFO_DIR = OUT_DIR+'info/'
CODE_DIR = OUT_DIR+'codes/'

folderColumnDict = {
  EXTRACTION_DIR: featureFileColumns,
  INFO_DIR: infoFileColumns,
  CODE_DIR: codeFileColumns,
}

#the results are written to temporary files first, so a stopped process does not damage the last result
def startFiles(name):
  for folder, columns in folderColumnDict.items():
    checkDir(folder)
    pd.DataFrame(columns=columns).to_csv(getPath(folder, name, True), index=False, encoding='utf-8', lineterminator='\n')

def appendFiles(name, statement_df, code_df):
  for folder, columns in folderColumnDict.items():
    data_df = code_df if folder == CODE_DIR else statement_df
    data_df[columns].to_csv(
      getPath(folder, name, True), mode='a', index=False, header=False, encoding='utf-8', lineterminator='\n')

#replace the last result of this dataset
def finishFiles(name):
  for folder in folderColumnDict:
    os.replace(getPath(folder, name, True), getPath(folder, name))
  return getPath(EXTRACTION_DIR, name)

def getPath(folder, name, isTemporary=False):
  return folder+name+('.tmp' if isTemporary else '.csv')
