from collections import deque
from concurrent.futures import ProcessPoolExecutor

#run the function for every item of a generator, the results keep the order of the items
#only a few items are loaded at the same time, so the memory stays small
def runParallel(function, items, totalProcess):
  with ProcessPoolExecutor(totalProcess) as pool:
    waiting = deque()
    for item in items:
      waiting.append(pool.submit(function, *item))
      if len(waiting) >= totalProcess*2:
        yield waiting.popleft().result()
    while waiting:
      yield waiting.popleft().result()
