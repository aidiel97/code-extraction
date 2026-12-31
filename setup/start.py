import subprocess
import sys

from install import ROOT_DIR, PYTHON_PATH, install

#install everything (only when needed), then run the application inside .venv
if __name__ == "__main__":
  try:
    install()
    sys.exit(subprocess.call([str(PYTHON_PATH), 'main.py'], cwd=ROOT_DIR))
  except (KeyboardInterrupt, EOFError):
    sys.exit('\nApplication stopped.')
