# Benchmark package: Case Study 109

## Raw measurements
- `raw_mac/benchmark_results.csv`, `raw_mac/overfill_results.csv`, `raw_mac/environment.txt`: main benchmark, Apple Silicon Mac, macOS 27.0.1, CPython 3.14.10, 1 warm-up + 5 timed runs (median), seed 42.
- `raw_cloud_workloads/workload_results.csv`, `workload_environment.txt`: constructed workloads W1-W3, run separately in a Linux x86_64 cloud container (CPython 3.13.18). Compare ratios only; absolute times are from a different machine.

## Results table (Mac, median of 5 runs, target FPR 1%)

| n | Bloom B/key | Set B/key | Memory ratio | False negatives | Observed FPR | Bloom query (µs) | Set query (µs) |
|---|---|---|---|---|---|---|---|
| 1,000 | 1.30 | 60.98 | 47× | 0 | 0.88% | 1.303 | 0.022 |
| 5,000 | 1.22 | 132.90 | 109× | 0 | 0.90% | 1.302 | 0.018 |
| 10,000 | 1.21 | 80.45 | 67× | 0 | 1.06% | 1.296 | 0.020 |
| 50,000 | 1.20 | 69.95 | 58× | 0 | 1.10% | 1.289 | 0.023 |

Memory is a `sys.getsizeof` estimate, cross-checked with tracemalloc. Theoretical FPR is 1.00% at every size (m/n = 9.585 bits, k = 7).

Overfill (filter for 10,000 keys): observed FPR 0.01%, 0.05%, 0.19%, 1.01%, 5.93%, 16.01%, 43.29% at 0.25×, 0.5×, 0.75×, 1×, 1.5×, 2×, 3× load (theory 0.0004%, 0.03%, 0.24%, 1.00%, 5.79%, 15.75%, 43.60%).

## Interpretation
- The filter uses about 1.2 bytes per key at every size, 47–109× less than the hash set's estimate. The set's per-key cost jumps around because its table grows in powers of two.
- 0 false negatives at every size. Observed FPR stays within ±2 standard errors of 1.00%, so the slight rise with n is sampling noise.
- Query time is flat for both structures, as O(k) and O(1) predict. The filter is 51–72× slower per operation, a constant factor mostly due to SHA-256 running in interpreted Python while `set` is C.
- Accuracy depends on correct sizing: the FPR follows theory and reaches 43.29% at three times the design load.
- Workloads (cloud): in a 90%-absent stream the filter avoided 89,088 of 100,000 store lookups (FPR 1.01%). For 100 keys that are always present and need deletes, the hash set is the better choice: the filter saves only 11 KB, cannot delete and is about 50× slower.

## Graphs
`graphs/`: memory_comparison, false_positive_rate, query_comparison, insertion_comparison, overfill_fpr.
