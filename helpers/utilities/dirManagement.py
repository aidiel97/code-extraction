import os

def checkDir(directory):
  if not os.path.exists(directory):
    os.makedirs(directory)
    print(f"Directory '{directory}' created.")

#sorted, because the order of os.listdir is different on each operating system
def listFiles(directory, suffix=''):
  return sorted(
    f for f in os.listdir(directory)
    if f.endswith(suffix) and os.path.isfile(os.path.join(directory, f)))
