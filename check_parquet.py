import pyarrow.parquet as pq
paths = [
    "/home/adminmike/ai/datasets/ultrachat_200k/data/train_sft_0.parquet",
    "/home/adminmike/ai/datasets/Mixture-of-Thoughts/all/mot.parquet",
]
for p in paths:
    s = pq.ParquetFile(p).schema
    print(p)
    print(s)
