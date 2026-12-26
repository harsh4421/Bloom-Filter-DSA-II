"""
Assertion-based tests for BloomFilter and ExactHashSet.

Run either way from the project root:
    python -m tests.test_bloom_filter
    python -m pytest tests        (if pytest is installed)

Correctness invariants checked:
    I1  No false negatives: every inserted key is reported present.
    I2  One-sided error: if the filter says "absent", the key was never
        inserted (checked against the exact hash set as an oracle).
    I3  Idempotent insert: inserting a key again does not change any bit.
    I4  Bits are only ever set, never cleared, so the number of set bits
        never decreases as keys are added.
    I5  Every hash position lies in [0, m).
"""

import math
import random

from src.bloom_filter import BloomFilter
from src.exact_hash_set import ExactHashSet


def count_set_bits(bf):
    return sum(bin(byte).count("1") for byte in bf.bit_array)


# ---------------------------------------------------------------
# Hand-worked example (m = 20 bits, k = 3 positions)
# ---------------------------------------------------------------

def test_hand_worked_example():
    bf = BloomFilter(num_bits=20, num_hashes=3)

    # Expected positions, derived by hand from the SHA-256 double hashing:
    # h1 = first 8 digest bytes, h2 = next 8 bytes, position_i = (h1 + i*h2) mod 20
    assert bf.get_positions(101) == [14, 15, 16]
    assert bf.get_positions(205) == [18, 13, 8]
    assert bf.get_positions(302) == [0, 8, 16]

    for key in (101, 205, 302):
        bf.insert(key)

    # Bits 8 and 16 are shared (hash collisions), so 7 bits are set, not 9
    set_bits = [i for i in range(bf.m) if bf.get_bit(i)]
    assert set_bits == [0, 8, 13, 14, 15, 16, 18]

    # True negative: 999 maps to [14, 7, 0]; bit 7 is clear
    assert bf.get_positions(999) == [14, 7, 0]
    assert bf.contains(999) is False

    # False positive: 4 was never inserted, but maps to [14, 16, 18],
    # all set by 101 and 205. This is why a positive means "possibly present".
    assert bf.get_positions(4) == [14, 16, 18]
    assert bf.contains(4) is True


# ---------------------------------------------------------------
# Configuration and invalid input
# ---------------------------------------------------------------

def test_sized_configuration_matches_formula():
    bf = BloomFilter(expected_items=10000, false_positive_rate=0.01)
    assert bf.m == math.ceil(-(10000 * math.log(0.01)) / (math.log(2) ** 2))
    assert bf.m == 95851
    assert bf.k == 7


def test_manual_configuration():
    bf = BloomFilter(num_bits=1000, num_hashes=4)
    assert bf.m == 1000
    assert bf.k == 4
    assert len(bf.bit_array) == 125


def test_partial_override():
    bf = BloomFilter(expected_items=1000, false_positive_rate=0.01, num_hashes=3)
    assert bf.m == 9586
    assert bf.k == 3


def expect_value_error(**kwargs):
    try:
        BloomFilter(**kwargs)
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError for {kwargs}")


def test_invalid_parameters_rejected():
    expect_value_error(expected_items=0, false_positive_rate=0.01)
    expect_value_error(expected_items=-5, false_positive_rate=0.01)
    expect_value_error(expected_items=100, false_positive_rate=0)
    expect_value_error(expected_items=100, false_positive_rate=1)
    expect_value_error(expected_items=100, false_positive_rate=1.5)
    expect_value_error()
    expect_value_error(num_bits=100)
    expect_value_error(num_bits=0, num_hashes=3)
    expect_value_error(num_bits=100, num_hashes=0)
    expect_value_error(num_bits=10.5, num_hashes=3)


# ---------------------------------------------------------------
# Invariants
# ---------------------------------------------------------------

def test_positions_in_range():
    bf = BloomFilter(num_bits=97, num_hashes=5)
    for key in range(5000):
        positions = bf.get_positions(key)
        assert len(positions) == 5
        assert all(0 <= p < 97 for p in positions)


def test_no_false_negatives():
    bf = BloomFilter(expected_items=10000, false_positive_rate=0.01)
    keys = list(range(1000000, 1010000))
    for key in keys:
        bf.insert(key)
    false_negatives = sum(1 for key in keys if not bf.contains(key))
    assert false_negatives == 0


def test_oracle_agreement():
    # The exact hash set is the independent oracle.
    rng = random.Random(7)
    bf = BloomFilter(expected_items=2000, false_positive_rate=0.01)
    hs = ExactHashSet()

    for key in rng.sample(range(10**6), 2000):
        bf.insert(key)
        hs.insert(key)

    for key in range(10**6 // 50):
        if hs.contains(key):
            assert bf.contains(key), "false negative"
        if not bf.contains(key):
            assert not hs.contains(key), "filter said absent for an inserted key"


def test_duplicate_insert_does_not_change_bits():
    bf = BloomFilter(expected_items=100, false_positive_rate=0.01)
    bf.insert("event-42")
    snapshot = bytes(bf.bit_array)
    for _ in range(10):
        bf.insert("event-42")
    assert bytes(bf.bit_array) == snapshot
    # The insertion counter counts calls, not distinct keys
    assert bf.insertions == 11


def test_set_bits_never_decrease():
    bf = BloomFilter(expected_items=500, false_positive_rate=0.01)
    previous = 0
    for key in range(500):
        bf.insert(key)
        current = count_set_bits(bf)
        assert current >= previous
        previous = current


# ---------------------------------------------------------------
# Boundary and adversarial cases
# ---------------------------------------------------------------

def test_empty_filter_reports_nothing():
    bf = BloomFilter(expected_items=100, false_positive_rate=0.01)
    assert not any(bf.contains(key) for key in range(1000))
    assert bf.theoretical_false_positive_rate() == 0.0


def test_saturated_filter_reports_everything():
    bf = BloomFilter(num_bits=64, num_hashes=3)
    for key in range(1000):
        bf.insert(key)
    assert count_set_bits(bf) == 64
    assert all(bf.contains(key) for key in range(10**6, 10**6 + 1000))


def test_overfilled_filter_exceeds_target():
    # Designed for 1,000 keys at 1%, then given 3,000 keys
    bf = BloomFilter(expected_items=1000, false_positive_rate=0.01)
    for key in range(3000):
        bf.insert(key)
    absent = range(10**6, 10**6 + 10000)
    observed = sum(bf.contains(key) for key in absent) / 10000
    assert observed > 0.05
    assert bf.theoretical_false_positive_rate() > 0.05


def test_string_keys_and_type_conversion():
    bf = BloomFilter(expected_items=100, false_positive_rate=0.01)
    bf.insert("user:42|login")
    assert bf.contains("user:42|login")
    # Keys are hashed via str(item), so 42 and "42" are the same key
    bf.insert(42)
    assert bf.contains("42")


# ---------------------------------------------------------------
# Exact hash set baseline
# ---------------------------------------------------------------

def test_exact_hash_set_operations():
    hs = ExactHashSet()
    for key in (101, 205, 302, 101):
        hs.insert(key)
    assert hs.size() == 3
    assert hs.contains(205)
    assert not hs.contains(999)
    hs.delete(205)
    assert not hs.contains(205)
    assert hs.size() == 2
    hs.delete(999)  # deleting an absent key is a no-op
    assert hs.size() == 2


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items())
             if name.startswith("test_") and callable(fn)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except AssertionError as error:
            failed += 1
            print(f"FAIL  {name}: {error}")
    print(f"\n{len(tests) - failed}/{len(tests)} tests passed")
    raise SystemExit(1 if failed else 0)
