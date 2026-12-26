
from src.bloom_filter import BloomFilter

# Create Bloom Filter
bf = BloomFilter(
    expected_items=1000,
    false_positive_rate=0.01
)

# Insert elements
student_ids = [101, 205, 302, 405, 501]

for student_id in student_ids:
    bf.insert(student_id)

# Check inserted elements
print("Checking inserted elements:")

for student_id in student_ids:
    print(student_id, ":", bf.contains(student_id))

# Check elements that were not inserted
print("\nChecking new elements:")

test_ids = [999, 888, 777, 666]

for student_id in test_ids:
    print(student_id, ":", bf.contains(student_id))

# Display filter configuration
print("\nBloom Filter Information")
print("Bit array size:", bf.m)
print("Hash functions:", bf.k)
print("Inserted items:", bf.insertions)

print(
    "Theoretical FPR:",
    round(bf.theoretical_false_positive_rate() * 100, 4),
    "%"
)
