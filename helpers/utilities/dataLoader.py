import pandas as pd
import pyarrow.parquet as pq

#read the files part by part, because some datasets are too large for the memory
#the row number continues between files, maxRows 0 reads all rows
def loadParts(filePaths, partSize, maxRows=0):
  total = 0
  for filePath in filePaths:
    for part_df in readFile(filePath, partSize):
      if maxRows > 0:
        part_df = part_df.head(maxRows-total)
      if len(part_df) == 0:
        return
      part_df.index = range(total, total+len(part_df))
      total += len(part_df)
      yield part_df

def readFile(filePath, partSize):
  if filePath.lower().endswith('.parquet'):
    for batch in pq.ParquetFile(filePath).iter_batches(batch_size=partSize):
      yield batch.to_pandas()
  else:
    #all columns as text, so a value looks the same in every part
    yield from pd.read_csv(filePath, dtype=str, chunksize=partSize)
