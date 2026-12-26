"""Workload experiments for the Further Investigation questions.

W1  Screening stream (favours the Bloom filter's purpose):
    10,000 keys stored, then a stream of 100,000 queries of which 90% are
    absent. Queries dominate; inserts happen once per key.
W2  Baseline-favouring input:
    100 keys only, every query is for a stored key (all present), and the
    workload needs deletes. The Bloom filter cannot exit early, cannot
    delete, and saves only a few kilobytes.
W3  Stress input for the Bloom filter:
    a filter designed for 1,000 keys receives 3,000 distinct keys
    (3x overfill), then 10,000 absent keys are queried.

Each workload: 1 untimed warm-up + 5 timed runs, median reported.
Writes results/workload_results.csv and results/workload_environment.txt.
"""

import csv
import platform
import random
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

from src.bloom_filter import BloomFilter
from src.exact_hash_set import ExactHashSet

REPEATS = 5
SEED = 42
P = 0.01
OUT = Path("results")
OUT.mkdir(exist_ok=True)


def median_time(fn):
    fn()  # warm-up
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def bloom_bytes(bf):
    return sys.getsizeof(bf) + sys.getsizeof(bf.bit_array)


def set_bytes(hs):
    return sys.getsizeof(hs.data) + sum(sys.getsizeof(x) for x in hs.data)


def run_queries(structure, queries):
    hits = 0
    for q in queries:
        if structure.contains(q):
            hits += 1
    return hits


rows = []
rng = random.Random(SEED)

# ---------------- W1: screening stream ----------------
n = 10_000
keys = list(range(1_000_000, 1_000_000 + n))
present = [rng.choice(keys) for _ in range(10_000)]
absent = list(range(2_000_000, 2_090_000))
stream = present + absent
rng.shuffle(stream)

bf = BloomFilter(expected_items=n, false_positive_rate=P)
hs = ExactHashSet()
for x in keys:
    bf.insert(x)
    hs.insert(x)

bf_hits = run_queries(bf, stream)
hs_hits = run_queries(hs, stream)
rows.append({
    "workload": "W1 screening stream",
    "keys": n, "queries": len(stream), "absent_share": 0.9,
    "bloom_bytes": bloom_bytes(bf), "set_bytes": set_bytes(hs),
    "bloom_query_total_s": median_time(lambda: run_queries(bf, stream)),
    "set_query_total_s": median_time(lambda: run_queries(hs, stream)),
    "bloom_positives": bf_hits, "true_positives": hs_hits,
    "false_positives": bf_hits - hs_hits,
    "note": "store lookups avoided = queries - bloom_positives",
})

# ---------------- W2: baseline-favouring input ----------------
n = 100
keys = list(range(1_000_000, 1_000_000 + n))
queries = [rng.choice(keys) for _ in range(100_000)]   # all present

bf = BloomFilter(expected_items=n, false_positive_rate=P)
hs = ExactHashSet()
for x in keys:
    bf.insert(x)
    hs.insert(x)

bf_hits = run_queries(bf, queries)
hs_hits = run_queries(hs, queries)

# Deletes: the set supports them; the Bloom filter has no delete.
to_delete = keys[:50]
hs_del = ExactHashSet()
for x in keys:
    hs_del.insert(x)
for x in to_delete:
    hs_del.delete(x)
set_after_delete = sum(hs_del.contains(x) for x in to_delete)
bloom_after_delete = sum(bf.contains(x) for x in to_delete)   # cannot remove

rows.append({
    "workload": "W2 small, all-present, needs delete",
    "keys": n, "queries": len(queries), "absent_share": 0.0,
    "bloom_bytes": bloom_bytes(bf), "set_bytes": set_bytes(hs),
    "bloom_query_total_s": median_time(lambda: run_queries(bf, queries)),
    "set_query_total_s": median_time(lambda: run_queries(hs, queries)),
    "bloom_positives": bf_hits, "true_positives": hs_hits,
    "false_positives": bf_hits - hs_hits,
    "note": (f"after deleting 50 keys: set reports {set_after_delete}/50 "
             f"present, Bloom filter still reports {bloom_after_delete}/50"),
})

# ---------------- W3: stress input (3x overfill) ----------------
design_n = 1_000
keys = list(range(1_000_000, 1_000_000 + 3 * design_n))
absent = list(range(2_000_000, 2_010_000))

bf = BloomFilter(expected_items=design_n, false_positive_rate=P)
hs = ExactHashSet()
for x in keys:
    bf.insert(x)
    hs.insert(x)
fp = run_queries(bf, absent)
fn = sum(not bf.contains(x) for x in keys)
rows.append({
    "workload": "W3 stress: 3x overfill",
    "keys": len(keys), "queries": len(absent), "absent_share": 1.0,
    "bloom_bytes": bloom_bytes(bf), "set_bytes": set_bytes(hs),
    "bloom_query_total_s": median_time(lambda: run_queries(bf, absent)),
    "set_query_total_s": median_time(lambda: run_queries(hs, absent)),
    "bloom_positives": fp, "true_positives": 0, "false_positives": fp,
    "note": f"design n = 1000; false negatives = {fn}; "
            f"theoretical FPR = {bf.theoretical_false_positive_rate():.4f}",
})

with open(OUT / "workload_results.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

with open(OUT / "workload_environment.txt", "w") as f:
    f.write(f"date: {datetime.now().isoformat(timespec='seconds')}\n")
    f.write(f"python: {platform.python_implementation()} {platform.python_version()}\n")
    f.write(f"platform: {platform.platform()}\n")
    f.write(f"machine: {platform.machine()}\n")
    f.write(f"repeats: 1 warm-up + {REPEATS} timed, median\nseed: {SEED}\n")

for r in rows:
    print(r)
