"""F2 – Linear Search and Custom Hash Table (Separate Chaining).

Linear search scans every record sequentially (no extra memory or sorting
required). The custom Hash Table maps keys to bucket indices using a manual
polynomial rolling hash function and handles collisions with linked-list
separate chaining — never using Python's built-in dict.
"""

import time


def normalize_text(text):
    """Lowercase, trim, and collapse repeated whitespace manually."""
    if text is None:
        return ""
    cleaned = str(text).strip().lower()
    chars = []
    prev_space = False
    for ch in cleaned:
        if ch.isspace():
            if not prev_space:
                chars.append(" ")
            prev_space = True
        else:
            chars.append(ch)
            prev_space = False
    return "".join(chars)


def linear_search_by_name(items, query):
    """Scan all records sequentially to find items whose name contains query.

    Returns (matches, comparisons, elapsed_ms).
    Time Complexity: O(n).
    Space Complexity: O(k) for k matched records.
    """
    needle = normalize_text(query)
    matches = []
    comparisons = 0

    start = time.perf_counter()
    if needle:
        for item in items:
            comparisons += 1
            haystack = normalize_text(item.get("name", ""))
            if needle in haystack:
                matches.append(item)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return matches, comparisons, elapsed_ms


def linear_search_by_category(items, category):
    """Scan all records sequentially to find items matching a category exactly.

    Returns (matches, comparisons, elapsed_ms).
    Time Complexity: O(n).
    Space Complexity: O(k) for k matched records.
    """
    target = normalize_text(category)
    matches = []
    comparisons = 0

    start = time.perf_counter()
    if target:
        for item in items:
            comparisons += 1
            if normalize_text(item.get("category", "")) == target:
                matches.append(item)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    return matches, comparisons, elapsed_ms


class HashNode:
    """A single node inside a Hash Table separate-chaining bucket."""

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.next = None


class HashTable:
    """Custom Hash Table using separate chaining (linked list per bucket).

    Used for exact O(1)-average lookup by Item ID.
    """

    def __init__(self, capacity=31):
        # Prime default capacity spreads keys more evenly across buckets
        self.capacity = capacity
        self.buckets = [None] * capacity
        self._size = 0

    def _hash(self, key):
        """Polynomial rolling hash using character ASCII/Unicode codes."""
        normalized = normalize_text(key)
        hash_value = 0
        prime = 31
        for ch in normalized:
            hash_value = (hash_value * prime + ord(ch)) % self.capacity
        return hash_value

    def count(self):
        """Return total key-value pairs currently stored."""
        return self._size

    def clear(self):
        """Reset all buckets to empty."""
        self.buckets = [None] * self.capacity
        self._size = 0

    def insert(self, key, value):
        """Insert or update a (key, value) pair in the hash table.

        Time Complexity: O(1) average, O(n) worst case (all keys collide).
        """
        norm_key = normalize_text(key)
        index = self._hash(norm_key)
        head = self.buckets[index]

        # Check if key already exists in this bucket chain
        current = head
        while current is not None:
            if current.key == norm_key:
                current.value = value
                return False  # Updated existing key
            current = current.next

        # Insert new node at head of bucket chain (O(1))
        new_node = HashNode(norm_key, value)
        new_node.next = head
        self.buckets[index] = new_node
        self._size += 1
        return True  # Inserted new key

    def search(self, key):
        """Search for an exact key. Returns (value_or_None, comparisons).

        Returns (None, comparisons) when the key is missing.
        Time Complexity: O(1) average, O(n) worst case.
        """
        norm_key = normalize_text(key)
        index = self._hash(norm_key)
        current = self.buckets[index]
        comparisons = 0

        while current is not None:
            comparisons += 1
            if current.key == norm_key:
                return current.value, comparisons
            current = current.next

        return None, comparisons

    def search_with_timing(self, key):
        """Search for a key and measure elapsed time in milliseconds."""
        start = time.perf_counter()
        value, comparisons = self.search(key)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return value, comparisons, elapsed_ms

    def delete(self, key):
        """Delete a key from the hash table. Returns True if removed."""
        norm_key = normalize_text(key)
        index = self._hash(norm_key)
        current = self.buckets[index]
        previous = None

        while current is not None:
            if current.key == norm_key:
                if previous is None:
                    self.buckets[index] = current.next
                else:
                    previous.next = current.next
                self._size -= 1
                return True
            previous = current
            current = current.next

        return False

    def collision_stats(self):
        """Report bucket occupancy and collision metrics for viva/debugging."""
        used_buckets = 0
        collisions = 0
        max_chain = 0

        for head in self.buckets:
            chain_len = 0
            current = head
            while current is not None:
                chain_len += 1
                current = current.next
            if chain_len > 0:
                used_buckets += 1
                if chain_len > 1:
                    collisions += chain_len - 1
                if chain_len > max_chain:
                    max_chain = chain_len

        return {
            "capacity": self.capacity,
            "total_entries": self._size,
            "used_buckets": used_buckets,
            "collisions": collisions,
            "max_chain_length": max_chain,
            "load_factor": round(self._size / self.capacity, 2) if self.capacity else 0.0,
        }


class MultiValueHashTable:
    """Custom separate-chaining Hash Table that stores multiple items per key.

    Used for:
    - F2: Exact lookup by normalized item name (handles duplicate item names).
    - F4: Indexing Found items by category.
    """

    def __init__(self, capacity=23):
        self.capacity = capacity
        self.buckets = [None] * capacity
        self._size = 0

    def _hash(self, key):
        normalized = normalize_text(key)
        hash_value = 0
        prime = 31
        for ch in normalized:
            hash_value = (hash_value * prime + ord(ch)) % self.capacity
        return hash_value

    def clear(self):
        self.buckets = [None] * self.capacity
        self._size = 0

    def count(self):
        return self._size

    def insert(self, key, item_id, value):
        """Insert (item_id, value) under key, updating if same (key, item_id) exists."""
        norm_key = normalize_text(key)
        index = self._hash(norm_key)
        current = self.buckets[index]

        while current is not None:
            if current.key == norm_key and current.value[0] == item_id:
                current.value = (item_id, value)
                return False
            current = current.next

        new_node = HashNode(norm_key, (item_id, value))
        new_node.next = self.buckets[index]
        self.buckets[index] = new_node
        self._size += 1
        return True

    def search_all(self, key):
        """Return (list_of_matching_items, comparisons) for a normalized key."""
        norm_key = normalize_text(key)
        index = self._hash(norm_key)
        current = self.buckets[index]
        results = []
        comparisons = 0

        while current is not None:
            comparisons += 1
            if current.key == norm_key:
                results.append(current.value[1])
            current = current.next

        return results, comparisons

    def search_all_with_timing(self, key):
        start = time.perf_counter()
        results, comparisons = self.search_all(key)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return results, comparisons, elapsed_ms

    def delete(self, key, item_id):
        """Remove a specific (key, item_id) entry from the bucket chain."""
        norm_key = normalize_text(key)
        index = self._hash(norm_key)
        current = self.buckets[index]
        previous = None

        while current is not None:
            if current.key == norm_key and current.value[0] == item_id:
                if previous is None:
                    self.buckets[index] = current.next
                else:
                    previous.next = current.next
                self._size -= 1
                return True
            previous = current
            current = current.next

        return False
