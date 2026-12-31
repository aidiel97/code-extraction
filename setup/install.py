import shutil
import subprocess
import sys
import venv
from pathlib import Path

SETUP_DIR = Path(__file__).resolve().parent
ROOT_DIR = SETUP_DIR.parent
VENV_DIR = ROOT_DIR/'.venv'
PYTHON_PATH = VENV_DIR/('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
REQUIREMENTS = SETUP_DIR/'requirements.txt'
INSTALLED = VENV_DIR/'installed.txt' #copy of requirements.txt from the last success installation
ENV_FILE = ROOT_DIR/'.env'

def checkPythonVersion():
  if sys.version_info < (3, 11):
    sys.exit('Python 3.11 or newer is required, your version is '+sys.version.split()[0])

def createVenv():
  try:
    venv.create(VENV_DIR, with_pip=True)
  except (subprocess.CalledProcessError, OSError) as e:
    shutil.rmtree(VENV_DIR, ignore_errors=True) #remove the incomplete .venv
    print(e)
    sys.exit('Failed to create .venv. On Debian/Ubuntu, run: sudo apt install python3-venv')

#libraries are installed in .venv, so they do not affect other projects
def installLibraries():
  if PYTHON_PATH.exists() and INSTALLED.exists() and INSTALLED.read_text() == REQUIREMENTS.read_text():
    print('All libraries are already installed.')
    return

  print('Installing libraries, please wait...')
  if not PYTHON_PATH.exists():
    createVenv()
  result = subprocess.run([str(PYTHON_PATH), '-m', 'pip', 'install', '--disable-pip-version-check', '-r', str(REQUIREMENTS)])
  if result.returncode != 0:
    sys.exit('Installation failed, please check your internet connection and the message above.')
  shutil.copy(REQUIREMENTS, INSTALLED)
  print('All libraries successfully installed.')

def setupEnv():
  if ENV_FILE.exists():
    return
  shutil.copy(ROOT_DIR/'.env.example', ENV_FILE)
  print('.env file created, you can change the datasets and other settings there.')

def install():
  checkPythonVersion()
  installLibraries()
  setupEnv()

if __name__ == "__main__":
  install()
