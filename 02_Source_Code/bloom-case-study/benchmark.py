
import os
import sys
import csv
import random
import time
import platform
import statistics
import tracemalloc
from datetime import datetime
from pathlib import Path

from src.bloom_filter import BloomFilter
from src.exact_hash_set import ExactHashSet


# Configuration
DATASET_SIZES = [1000, 5000, 10000, 50000]
QUERY_COUNT = 10000          # present queries AND absent queries, each
TARGET_FPR = 0.01
REPEATS = 5                  # timed runs per dataset size
SEED = 42

# Overfill experiment: one filter designed for OVERFILL_DESIGN_N keys,
# then loaded with a multiple of that many keys
OVERFILL_DESIGN_N = 10000
OVERFILL_LOADS = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0]

random.seed(SEED)

OUTPUT_DIR = Path("results")
OUTPUT_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------------
# Memory measurement
# ---------------------------------------------------------------

def estimate_bloom_memory(bf):
    # Object header + packed bit array (sys.getsizeof estimate)
    return sys.getsizeof(bf) + sys.getsizeof(bf.bit_array)


def estimate_hashset_memory(hs):
    # Set table + every stored int object (sys.getsizeof estimate)
    return (
        sys.getsizeof(hs.data)
        + sum(sys.getsizeof(x) for x in hs.data)
    )


def traced_memory(build):
    # Cross-check: bytes still allocated after building the structure,
    # measured with tracemalloc. Keys already exist in `dataset`, so this
    # counts only memory the structure itself allocates.
    tracemalloc.start()
    before = tracemalloc.get_traced_memory()[0]
    structure = build()
    after = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return after - before, structure


# ---------------------------------------------------------------
# Timing helpers
# ---------------------------------------------------------------

def time_inserts(structure, dataset):
    start = time.perf_counter()
    for item in dataset:
        structure.insert(item)
    return time.perf_counter() - start


def time_queries(structure, queries):
    start = time.perf_counter()
    answers = [structure.contains(x) for x in queries]
    return time.perf_counter() - start, answers


# ---------------------------------------------------------------
# Main experiment
# ---------------------------------------------------------------

def run_experiment(n):

    print(f"\nTesting {n} elements ({REPEATS} repeats)...")

    dataset = list(range(1000000, 1000000 + n))

    # Equal query counts for every n: 10,000 present (sampled with
    # replacement, so n < 10,000 works) and 10,000 absent
    present = random.choices(dataset, k=QUERY_COUNT)
    absent = list(range(2000000, 2000000 + QUERY_COUNT))

    timings = {name: [] for name in (
        "bloom_insert", "hashset_insert",
        "bloom_present", "bloom_absent",
        "hashset_present", "hashset_absent",
    )}

    # One untimed warm-up run so caches and allocator state settle
    warm_bf, warm_hs = BloomFilter(n, TARGET_FPR), ExactHashSet()
    time_inserts(warm_bf, dataset)
    time_inserts(warm_hs, dataset)
    time_queries(warm_bf, present)
    time_queries(warm_hs, present)

    for _ in range(REPEATS):
        bf = BloomFilter(n, TARGET_FPR)
        hs = ExactHashSet()

        timings["bloom_insert"].append(time_inserts(bf, dataset))
        timings["hashset_insert"].append(time_inserts(hs, dataset))

        t, bloom_present = time_queries(bf, present)
        timings["bloom_present"].append(t)
        t, bloom_absent = time_queries(bf, absent)
        timings["bloom_absent"].append(t)

        t, hashset_present = time_queries(hs, present)
        timings["hashset_present"].append(t)
        t, hashset_absent = time_queries(hs, absent)
        timings["hashset_absent"].append(t)

    # Correctness (answers are identical in every repeat)
    false_negatives = bloom_present.count(False)
    false_positives = sum(bloom_absent)
    # The exact hash set is the oracle: it must be right on every query
    hashset_errors = hashset_present.count(False) + sum(hashset_absent)
    # Every key the oracle holds must also pass the Bloom filter
    oracle_disagreements = sum(
        1 for h, b in zip(hashset_present, bloom_present) if h and not b
    )

    observed_fpr = false_positives / len(absent)
    theoretical_fpr = bf.theoretical_false_positive_rate()
    fpr_std_error = (theoretical_fpr * (1 - theoretical_fpr) / len(absent)) ** 0.5

    # Memory
    bloom_memory = estimate_bloom_memory(bf)
    hashset_memory = estimate_hashset_memory(hs)

    def build_bloom():
        b = BloomFilter(n, TARGET_FPR)
        for item in dataset:
            b.insert(item)
        return b

    def build_hashset():
        h = ExactHashSet()
        for item in dataset:
            h.insert(item)
        return h

    bloom_traced, _ = traced_memory(build_bloom)
    hashset_traced, _ = traced_memory(build_hashset)

    med = {name: statistics.median(v) for name, v in timings.items()}
    low = {name: min(v) for name, v in timings.items()}
    spread = {name: statistics.stdev(v) if len(v) > 1 else 0.0
              for name, v in timings.items()}

    total_queries = len(present) + len(absent)
    bloom_query = med["bloom_present"] + med["bloom_absent"]
    hashset_query = med["hashset_present"] + med["hashset_absent"]

    result = {
        "elements": n,
        "repeats": REPEATS,
        "bloom_bits": bf.m,
        "hash_functions": bf.k,
        "bits_per_key": bf.m / n,

        # Memory
        "bloom_memory_bytes": bloom_memory,
        "hashset_memory_bytes": hashset_memory,
        "bloom_bytes_per_key": bloom_memory / n,
        "hashset_bytes_per_key": hashset_memory / n,
        "bloom_tracemalloc_bytes": bloom_traced,
        "hashset_tracemalloc_bytes": hashset_traced,

        # Insertion (median of REPEATS runs, plus min and stdev)
        "bloom_insert_seconds": med["bloom_insert"],
        "bloom_insert_min_seconds": low["bloom_insert"],
        "bloom_insert_stdev_seconds": spread["bloom_insert"],
        "hashset_insert_seconds": med["hashset_insert"],
        "hashset_insert_min_seconds": low["hashset_insert"],
        "hashset_insert_stdev_seconds": spread["hashset_insert"],
        "bloom_insert_us_per_key": med["bloom_insert"] / n * 1e6,
        "hashset_insert_us_per_key": med["hashset_insert"] / n * 1e6,

        # Queries (median; present and absent timed separately)
        "query_count": total_queries,
        "bloom_query_seconds": bloom_query,
        "hashset_query_seconds": hashset_query,
        "bloom_present_query_seconds": med["bloom_present"],
        "bloom_absent_query_seconds": med["bloom_absent"],
        "hashset_present_query_seconds": med["hashset_present"],
        "hashset_absent_query_seconds": med["hashset_absent"],
        "bloom_query_us": bloom_query / total_queries * 1e6,
        "hashset_query_us": hashset_query / total_queries * 1e6,

        # Correctness
        "false_negatives": false_negatives,
        "hashset_errors": hashset_errors,
        "oracle_disagreements": oracle_disagreements,
        "false_positives": false_positives,
        "observed_fpr": observed_fpr,
        "theoretical_fpr": theoretical_fpr,
        "fpr_std_error": fpr_std_error,
    }

    print("Bloom Filter memory:", bloom_memory, "bytes",
          f"({bloom_memory / n:.2f} B/key)")
    print("Hash Set memory:", hashset_memory, "bytes",
          f"({hashset_memory / n:.2f} B/key)")
    print(f"Median time per query: Bloom {result['bloom_query_us']:.3f} us, "
          f"Hash Set {result['hashset_query_us']:.3f} us")
    print("False negatives:", false_negatives)
    print("False positives:", false_positives)
    print("Observed FPR:", round(observed_fpr * 100, 4), "%")
    print("Theoretical FPR:", round(theoretical_fpr * 100, 4), "%")

    return result


# ---------------------------------------------------------------
# Overfill experiment: how FPR grows as insertions exceed the design
# ---------------------------------------------------------------

def run_overfill_experiment():

    print(f"\nOverfill experiment (designed for {OVERFILL_DESIGN_N} "
          f"keys at {TARGET_FPR:.0%})...")

    absent = list(range(9000000, 9000000 + QUERY_COUNT))
    rows = []

    for load in OVERFILL_LOADS:
        inserted = int(OVERFILL_DESIGN_N * load)
        bf = BloomFilter(OVERFILL_DESIGN_N, TARGET_FPR)

        for item in range(1000000, 1000000 + inserted):
            bf.insert(item)

        false_positives = sum(bf.contains(x) for x in absent)
        set_bits = sum(bin(byte).count("1") for byte in bf.bit_array)
        fill_ratio = set_bits / bf.m

        rows.append({
            "design_elements": OVERFILL_DESIGN_N,
            "inserted_elements": inserted,
            "load_factor": load,
            "bloom_bits": bf.m,
            "hash_functions": bf.k,
            "fill_ratio": fill_ratio,
            "false_positives": false_positives,
            "observed_fpr": false_positives / len(absent),
            "theoretical_fpr": bf.theoretical_false_positive_rate(),
            "fill_ratio_fpr": fill_ratio ** bf.k,
        })

        print(f"  load {load:>4}x: observed "
              f"{false_positives / len(absent):.2%}, theoretical "
              f"{bf.theoretical_false_positive_rate():.2%}, "
              f"bits set {fill_ratio:.1%}")

    return rows


# ---------------------------------------------------------------
# Output
# ---------------------------------------------------------------

def write_csv(path, rows):
    with open(path, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def write_environment(path):
    lines = [
        f"Run date: {datetime.now().isoformat(timespec='seconds')}",
        f"Python: {platform.python_implementation()} {platform.python_version()}",
        f"OS: {platform.platform()}",
        f"Machine: {platform.machine()}",
        f"Processor: {platform.processor() or 'unknown'}",
        f"Logical CPUs: {os.cpu_count()}",
        "Timer: time.perf_counter",
        f"Repeats per size: {REPEATS} (median reported)",
        f"Random seed: {SEED}",
        f"Target FPR: {TARGET_FPR}",
        f"Queries per size: {QUERY_COUNT} present + {QUERY_COUNT} absent",
    ]
    path.write_text("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))


def main():

    results = [run_experiment(n) for n in DATASET_SIZES]
    overfill = run_overfill_experiment()

    write_csv(OUTPUT_DIR / "benchmark_results.csv", results)
    write_csv(OUTPUT_DIR / "overfill_results.csv", overfill)
    write_environment(OUTPUT_DIR / "environment.txt")

    print("\n------------------------------")
    print("ALL EXPERIMENTS COMPLETED")
    print("------------------------------")
    print("Results saved:", OUTPUT_DIR / "benchmark_results.csv")
    print("Overfill results saved:", OUTPUT_DIR / "overfill_results.csv")
    print("Environment saved:", OUTPUT_DIR / "environment.txt")

    if any(r["false_negatives"] for r in results):
        print("WARNING: false negatives detected")


if __name__ == "__main__":
    main()
