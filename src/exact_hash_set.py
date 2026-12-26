
class ExactHashSet:

    def __init__(self):
        # Create an empty Python set
        self.data = set()

    def insert(self, item):
        # Insert an element
        self.data.add(item)

    def contains(self, item):
        # Exact membership checking
        return item in self.data

    def delete(self, item):
        # Delete an element if it exists
        self.data.discard(item)

    def size(self):
        # Return number of stored elements
        return len(self.data)
