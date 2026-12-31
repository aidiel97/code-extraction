import time

import helpers.utilities.validator as validator
from helpers.utilities.screen import clearScreen

#return the selected dataset, sources come from DATASET_SOURCES in .env
def getDataset(sources):
  print("\n------------------------------------------")
  print("\t| List Available Datasets |")
  print("------------------------------------------\n")
  for i, source in enumerate(sources, start=1):
    print(str(i)+". "+source['name']+" ("+(source['host'] or source['folder'])+")")
  print("\n------------------------------------------")

  isValid, choose = validator.validateInput(input("Choose one dataset: "))
  if isValid and 0 <= choose < len(sources):
    return sources[choose]

  print("This Option Does Not Exist, Please Try Another Input!")
  time.sleep(3) # adding 3 seconds time delay
  clearScreen()
  return getDataset(sources)
