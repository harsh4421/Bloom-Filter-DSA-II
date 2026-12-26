# Changes made for Stage 2 gaps

- **A. Configurable m and k** (`src/bloom_filter.py`): optional `num_bits` and `num_hashes`. The default path is unchanged, so the original m = 9586 / 47926 / 95851 / 479253 and k = 7 are reproduced exactly.
- **B, C, D. Tests** (`tests/test_bloom_filter.py`): 15 assertion tests. Covers a hand-worked m = 20, k = 3 example (including a real false positive, key 4), no false negatives, hash-set oracle agreement, duplicate inserts, empty, saturated and overfilled filters, invalid parameters, string keys, and hash set insert/contains/delete/size.
- **E. Benchmark** (`benchmark.py`): one untimed warm-up run, 5 timed repeats (median, min, stdev), equal query counts (10,000 present + 10,000 absent at every size), present and absent queries timed separately, per-key and per-query columns, `false_negatives` and oracle columns, tracemalloc memory cross-check, and environment.txt.
- **F. Overfill experiment** (`benchmark.py`): writes results/overfill_results.csv.
- **Graphs** (`visualize.py`): memory and query graphs on a log scale; query graph shows time per query; FPR graph has ±2 standard error bars; new overfill_fpr.png.
- Original column names are kept, so older references to them still work. The values now mean medians over 5 runs.

# Added for the submission

- **workload.py**: three constructed inputs for the Further Investigation questions. W1 is a query-dominated screening stream (90% absent keys); W2 favours the hash set (100 keys, all queries present, deletes needed); W3 stresses the Bloom filter (3x overfill). Results were produced in a Linux cloud container (CPython 3.13.18), not on the Mac, and are recorded with their own environment file.
