
from src.exact_hash_set import ExactHashSet

# Create Hash Set
hs = ExactHashSet()

# Insert student IDs
student_ids = [101, 205, 302, 405, 501]

for student_id in student_ids:
    hs.insert(student_id)

# Search inserted elements
print("Checking inserted elements:")

for student_id in student_ids:
    print(student_id, ":", hs.contains(student_id))

# Search absent elements
print("\nChecking absent elements:")

test_ids = [999, 888, 777, 666]

for student_id in test_ids:
    print(student_id, ":", hs.contains(student_id))

print("\nTotal unique elements:", hs.size())
