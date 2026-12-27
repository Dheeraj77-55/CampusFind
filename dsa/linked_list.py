"""F1 – Singly Linked List for Active Item Management.

Each node stores one lost or found item record and a pointer (`next`) to the
following node. This avoids shifting elements in a contiguous array when items
are dynamically added or removed.
"""


class Node:
    """A single node inside the Singly Linked List."""

    def __init__(self, item):
        self.item = item  # Item record dictionary (single record data)
        self.next = None  # Reference to the next Node (or None at tail)


class SinglyLinkedList:
    """Manual Singly Linked List storing active CampusFind items."""

    def __init__(self):
        self.head = None
        self.tail = None
        self._size = 0

    def is_empty(self):
        """Return True if the list contains no items. Time: O(1)."""
        return self.head is None

    def count(self):
        """Return the number of active items stored. Time: O(1)."""
        return self._size

    def clear(self):
        """Remove all nodes from the linked list. Time: O(1)."""
        self.head = None
        self.tail = None
        self._size = 0

    def insert(self, item):
        """Insert a new item record at the tail of the list.

        Time Complexity: O(1) using the tail pointer.
        Space Complexity: O(1) extra space per inserted node.
        """
        new_node = Node(item)
        if self.head is None:
            self.head = new_node
            self.tail = new_node
        else:
            self.tail.next = new_node
            self.tail = new_node
        self._size += 1
        return item

    def find_by_id(self, item_id):
        """Traverse the list to locate an item by its item_id.

        Time Complexity: O(n).
        """
        current = self.head
        while current is not None:
            if current.item.get("item_id") == item_id:
                return current.item
            current = current.next
        return None

    def update(self, item_id, updated_item):
        """Update the record stored in the node matching item_id.

        Returns True if updated, False if not found.
        Time Complexity: O(n).
        """
        current = self.head
        while current is not None:
            if current.item.get("item_id") == item_id:
                current.item = updated_item
                return True
            current = current.next
        return False

    def delete(self, item_id):
        """Delete the node matching item_id and return its item record.

        Handles all cases: empty list, deleting head, deleting middle node,
        deleting tail, or missing item_id.
        Time Complexity: O(n).
        """
        current = self.head
        previous = None

        while current is not None:
            if current.item.get("item_id") == item_id:
                removed = current.item
                if previous is None:
                    # Deleting head node
                    self.head = current.next
                    if self.head is None:
                        self.tail = None
                else:
                    previous.next = current.next
                    if current.next is None:
                        # Deleted node was the tail
                        self.tail = previous
                self._size -= 1
                return removed

            previous = current
            current = current.next

        return None

    def traverse(self):
        """Visit every node from head to tail and return records in order.

        Time Complexity: O(n).
        Space Complexity: O(n) for the returned snapshot list.
        """
        results = []
        current = self.head
        while current is not None:
            results.append(current.item)
            current = current.next
        return results

    def display(self):
        """Alias for traverse(), matching textbook Linked List terminology."""
        return self.traverse()
