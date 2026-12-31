import os
from dotenv import load_dotenv

load_dotenv()

def getRequired(name):
  value = os.getenv(name)
  if not value:
    raise RuntimeError(name+' is not set, please complete your .env file (see .env.example)')
  return value

#value from .env is always a string, so it must be converted to boolean
def getBoolean(name, default='false'):
  return os.getenv(name, default).strip().lower() == 'true'

PROJECT_NAME = os.getenv('PROJECT_NAME', 'Code_Feature_Extraction')

#link or folder of each dataset, one for each line
DATASET_SOURCES = [line.strip() for line in getRequired('DATASET_SOURCES').splitlines() if line.strip()]
DOWNLOAD_DIR = os.path.join(os.getenv('DOWNLOAD_DIR') or 'datasets', '')
OUT_DIR = os.path.join(getRequired('OUT_DIR'), '') #make sure it ends with a separator

MAX_ROWS = int(os.getenv('MAX_ROWS') or 0)
#0 uses half of the processors
TOTAL_PROCESS = int(os.getenv('TOTAL_PROCESS') or 0) or max(1, (os.cpu_count() or 2)//2)
CLEAN_DATASETS = [name.strip().lower() for name in (os.getenv('CLEAN_DATASETS') or '').split(',') if name.strip()]
MIN_VULNERABILITY_SCORE = int(os.getenv('MIN_VULNERABILITY_SCORE') or 0)

FETCH_GITHUB = getBoolean('FETCH_GITHUB', 'true')
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN', '').strip()
