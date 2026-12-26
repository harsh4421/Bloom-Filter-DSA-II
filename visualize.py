
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Read benchmark results
df = pd.read_csv("results/benchmark_results.csv")
overfill = pd.read_csv("results/overfill_results.csv")

output = Path("results/graphs")
output.mkdir(parents=True, exist_ok=True)


def line_graph(x, series, xlabel, ylabel, title, filename, log_y=False):
    plt.figure(figsize=(9, 5))
    for label, values in series:
        plt.plot(x, values, marker="o", label=label)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    if log_y:
        plt.yscale("log")
    plt.legend()
    plt.grid(True, which="both", alpha=0.4)
    plt.savefig(output / filename, dpi=150, bbox_inches="tight")
    plt.close()


# Graph 1: Memory consumption (log scale: the two differ by ~50-100x)
line_graph(
    df["elements"],
    [("Bloom Filter", df["bloom_memory_bytes"]),
     ("Hash Set", df["hashset_memory_bytes"])],
    "Number of Elements", "Estimated Memory (Bytes, log scale)",
    "Memory Consumption Comparison (sys.getsizeof estimate)",
    "memory_comparison.png", log_y=True,
)

# Graph 2: False positive rate, with +/- 2 standard error band
plt.figure(figsize=(9, 5))
plt.errorbar(
    df["elements"], df["observed_fpr"] * 100,
    yerr=2 * df["fpr_std_error"] * 100,
    marker="o", capsize=4, label="Observed FPR (±2 standard errors)",
)
plt.plot(df["elements"], df["theoretical_fpr"] * 100,
         marker="o", label="Theoretical FPR")
plt.xlabel("Number of Elements")
plt.ylabel("False Positive Rate (%)")
plt.title("Bloom Filter False Positive Rate (10,000 absent queries per size)")
plt.legend()
plt.grid(True, alpha=0.4)
plt.savefig(output / "false_positive_rate.png", dpi=150, bbox_inches="tight")
plt.close()

# Graph 3: Time per query (median of repeats, log scale)
line_graph(
    df["elements"],
    [("Bloom Filter", df["bloom_query_us"]),
     ("Hash Set", df["hashset_query_us"])],
    "Number of Elements", "Median Time per Query (µs, log scale)",
    "Query Performance Comparison (20,000 queries per size)",
    "query_comparison.png", log_y=True,
)

# Graph 4: Total insertion time (median of repeats)
line_graph(
    df["elements"],
    [("Bloom Filter", df["bloom_insert_seconds"]),
     ("Hash Set", df["hashset_insert_seconds"])],
    "Number of Elements", "Median Total Insertion Time (Seconds)",
    "Insertion Performance Comparison",
    "insertion_comparison.png",
)

# Graph 5: Overfill - FPR as insertions exceed the design capacity
line_graph(
    overfill["load_factor"],
    [("Observed FPR", overfill["observed_fpr"] * 100),
     ("Theoretical FPR", overfill["theoretical_fpr"] * 100)],
    f"Load Factor (inserted / designed = {overfill['design_elements'][0]:,} keys)",
    "False Positive Rate (%)",
    "False Positive Rate as the Filter Is Overfilled (target 1%)",
    "overfill_fpr.png",
)

print("All five graphs generated successfully!")
