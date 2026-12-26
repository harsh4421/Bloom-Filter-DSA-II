# Case Study 109: Approximate Membership Filter Evaluation

Harsh Kumar · Roll No. 150096725105 · Cohort: Sam Altman · Batch: 2025–29  
B.Tech Computer Science and Engineering · Data Structures and Algorithms II · School of Future Tech, ITM Skills University

Bloom filter (SHA-256 double hashing, packed bit array) compared with an exact hash set (Python `set`).

## Folder structure

```
.
├── src/
│   ├── __init__.py
│   ├── bloom_filter.py       # BloomFilter
│   └── exact_hash_set.py     # ExactHashSet (baseline and test oracle)
├── tests/
│   ├── __init__.py
│   └── test_bloom_filter.py  # 15 assertion tests (invariants, boundary, invalid input)
├── main.py                   # Bloom filter demo
├── test_hash_set.py          # Hash set demo
├── benchmark.py              # Experiments -> results/*.csv, results/environment.txt
├── visualize.py              # Graphs -> results/graphs/*.png
├── workload.py               # Constructed workloads W1-W3 -> results/workload_results.csv
└── requirements.txt
```

## Run (from the project root)

```
pip install -r requirements.txt
python -m tests.test_bloom_filter     # or: python -m pytest tests
python main.py
python test_hash_set.py
python benchmark.py                   # about 5 seconds
python visualize.py
python workload.py                    # about 3 seconds
```

## Outputs

| File | Contents |
| --- | --- |
| results/benchmark_results.csv | Per dataset size: m, k, memory (total and per key), median/min/stdev timings over 5 repeats, per-query time, false negatives, oracle check, observed vs theoretical FPR |
| results/overfill_results.csv | Filter designed for 10,000 keys loaded at 0.25x to 3x: fill ratio, observed vs theoretical FPR |
| results/environment.txt | Python version, OS, CPU, date, repeats, seed |
| results/workload_results.csv | W1 screening stream (90% absent), W2 input that favours the hash set (100 keys, all present, deletes), W3 stress input (3x overfill) |
| results/workload_environment.txt | Machine and Python version for the workload run |
| results/graphs/ | memory_comparison, false_positive_rate, query_comparison, insertion_comparison, overfill_fpr |

## Configuring the Bloom filter

```python
BloomFilter(expected_items=10000, false_positive_rate=0.01)   # optimal m and k derived
BloomFilter(num_bits=20, num_hashes=3)                        # m and k set directly
BloomFilter(expected_items=1000, false_positive_rate=0.01, num_hashes=3)  # override k only
```

## Expected outputs (for checking a run)

- Tests: `15/15 tests passed`.
- `main.py`: inserted IDs report True, new IDs report False; bit array size 9586, 7 hash functions.
- `benchmark.py`: m = 9586 / 47926 / 95851 / 479253 and k = 7 at n = 1,000 / 5,000 / 10,000 / 50,000; `false_negatives` = 0 at every size; observed FPR close to 1%.
- `workload.py`: W2 shows the set reporting 0/50 deleted keys present while the Bloom filter still reports 50/50; W3 has 0 false negatives and FPR near the 43.60% theory.

Timings depend on the machine. Running the scripts creates `results/`; each run writes an environment file recording the machine and Python version. The report, presentation and measured results are submitted separately.
