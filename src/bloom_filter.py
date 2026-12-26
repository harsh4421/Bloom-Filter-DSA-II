
import hashlib
import math


class BloomFilter:

    def __init__(self, expected_items=None, false_positive_rate=None,
                 num_bits=None, num_hashes=None):
        # Two ways to configure the filter:
        #   1. Sized:  expected_items + false_positive_rate -> optimal m and k
        #   2. Manual: num_bits (m) + num_hashes (k) set directly
        # In mode 1, num_bits or num_hashes may also be given to override
        # just one of the derived values.
        manual = num_bits is not None and num_hashes is not None

        if not manual:
            # Validate input
            if expected_items is None or false_positive_rate is None:
                raise ValueError(
                    "Give expected_items and false_positive_rate, "
                    "or both num_bits and num_hashes"
                )

            if expected_items <= 0:
                raise ValueError("Expected items must be positive")

            if not 0 < false_positive_rate < 1:
                raise ValueError("False positive rate must be between 0 and 1")

        if num_bits is not None and (
            isinstance(num_bits, bool) or not isinstance(num_bits, int) or num_bits <= 0
        ):
            raise ValueError("num_bits must be a positive integer")

        if num_hashes is not None and (
            isinstance(num_hashes, bool) or not isinstance(num_hashes, int) or num_hashes <= 0
        ):
            raise ValueError("num_hashes must be a positive integer")

        self.expected_items = expected_items
        self.target_fpr = false_positive_rate

        # Bit array size: explicit, or optimal m = -n ln p / (ln 2)^2
        if num_bits is not None:
            self.m = num_bits
        else:
            self.m = math.ceil(
                -(expected_items * math.log(false_positive_rate))
                / (math.log(2) ** 2)
            )

        # Number of hash positions: explicit, or optimal k = (m / n) ln 2
        if num_hashes is not None:
            self.k = num_hashes
        else:
            self.k = max(1, round((self.m / expected_items) * math.log(2)))

        # Allocate packed bit array
        self.bit_array = bytearray((self.m + 7) // 8)

        # Track insertion count for reporting
        self.insertions = 0

    def get_positions(self, item):
        # Convert input to bytes
        data = str(item).encode("utf-8")

        # Generate a deterministic hash digest
        digest = hashlib.sha256(data).digest()

        # Derive two hash values
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:16], "big")

        # Avoid a zero step
        if h2 == 0:
            h2 = 1

        # Generate k positions using double hashing
        positions = []

        for i in range(self.k):
            position = (h1 + i * h2) % self.m
            positions.append(position)

        return positions

    def set_bit(self, position):
        byte_index = position // 8
        bit_index = position % 8

        self.bit_array[byte_index] |= (1 << bit_index)

    def get_bit(self, position):
        byte_index = position // 8
        bit_index = position % 8

        return (
            self.bit_array[byte_index] & (1 << bit_index)
        ) != 0

    def insert(self, item):
        positions = self.get_positions(item)

        for position in positions:
            self.set_bit(position)

        self.insertions += 1

    def contains(self, item):
        positions = self.get_positions(item)

        for position in positions:
            if not self.get_bit(position):
                return False

        return True

    def theoretical_false_positive_rate(self):
        return (1 - math.exp(
            -self.k * self.insertions / self.m
        )) ** self.k
