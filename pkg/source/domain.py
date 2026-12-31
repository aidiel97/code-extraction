import os
import re

import kagglehub
from huggingface_hub import snapshot_download

from helpers.common.globalConfig import DATASET_SOURCES, DOWNLOAD_DIR
from helpers.utilities.dirManagement import checkDir, listFiles
from helpers.utilities.watcher import watcherStart, watcherEnd

supportedFiles = ('.csv', '.parquet')

def downloadHuggingFace(datasetId, folder):
  snapshot_download(datasetId, repo_type='dataset', local_dir=folder, allow_patterns=['*'+suffix for suffix in supportedFiles])

def downloadKaggle(datasetId, folder):
  kagglehub.dataset_download(datasetId, output_dir=folder)

downloaderDict = {
  'huggingface.co': downloadHuggingFace,
  'kaggle.com': downloadKaggle,
}

#each source in .env is a link or a folder
def getSources():
  sources = [getOnlineSource(text) if '://' in text else getOfflineSource(text) for text in DATASET_SOURCES]
  names = [source['name'].lower() for source in sources]
  for name in names:
    if names.count(name) > 1:
      raise ValueError('More than one dataset in DATASET_SOURCES is named '+name+', the results would replace each other')
  return sources

def getOnlineSource(link):
  match = re.search(r'://(?:www\.)?([^/]+)/datasets/([\w.-]+)/([\w.-]+)', link)
  if match is None or match.group(1) not in downloaderDict:
    raise ValueError('Link is not supported: '+link+' (use a dataset link from '+' or '.join(downloaderDict)+')')
  host, owner, name = match.groups()
  return {'name': name, 'host': host, 'datasetId': owner+'/'+name, 'folder': DOWNLOAD_DIR+owner+'_'+name}

def getOfflineSource(location):
  folder = os.path.abspath(location)
  return {'name': os.path.basename(folder), 'host': None, 'datasetId': None, 'folder': folder}

#return the location of all data files, an online dataset is only downloaded once
def getDataFiles(source):
  if source['host'] is not None:
    downloadSource(source)
  elif not os.path.isdir(source['folder']):
    raise FileNotFoundError('Dataset folder not found: '+source['folder'])

  files = [os.path.join(folder, name) for folder, _, _ in sorted(os.walk(source['folder']))
    if '.cache' not in folder for name in listFiles(folder, supportedFiles)]
  if len(files) == 0:
    raise FileNotFoundError('No .csv or .parquet file in '+source['folder'])
  return files

def downloadSource(source):
  #this file is written after all files are complete, so a broken download is repeated
  completeFile = source['folder']+'/downloaded.txt'
  if os.path.exists(completeFile):
    return

  ctx = 'Download '+source['datasetId']+' from '+source['host']
  start = watcherStart(ctx)
  checkDir(source['folder'])
  downloaderDict[source['host']](source['datasetId'], source['folder'])
  with open(completeFile, 'w', encoding='utf-8') as f:
    f.write(source['host']+'/datasets/'+source['datasetId']+'\n')
  watcherEnd(ctx, start, True)
