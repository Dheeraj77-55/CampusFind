"""F6 – Custom Stack (LIFO) for Undo Deleted Items.

Implements a Stack from scratch using linked nodes (`top` pointer).
Every time an item is deleted, its record is pushed onto the stack.
Clicking "Undo Delete" pops the most recently deleted item (Last In, First Out)
and restores it across SQLite, the Linked List, and Hash Table indexes.
"""


class StackNode:
    """A single node inside the linked LIFO Stack."""

    def __init__(self, item):
        self.item = item
        self.next = None


class UndoStack:
    """Manual LIFO Stack storing recently deleted item records."""

    def __init__(self):
        self.top = None
        self._size = 0

    def is_empty(self):
        """Return True if there are no deleted items to restore. Time: O(1)."""
        return self.top is None

    def count(self):
        """Return the number of items currently on the stack. Time: O(1)."""
        return self._size

    def clear(self):
        """Reset the stack to empty. Time: O(1)."""
        self.top = None
        self._size = 0

    def push(self, item):
        """Push a deleted item record onto the top of the stack.

        Time Complexity: O(1).
        Space Complexity: O(1) extra space per pushed node.
        """
        new_node = StackNode(item)
        new_node.next = self.top
        self.top = new_node
        self._size += 1
        return item

    def pop(self):
        """Remove and return the most recently deleted item (top of stack).

        Returns None if the stack is empty.
        Time Complexity: O(1).
        """
        if self.top is None:
            return None

        removed_item = self.top.item
        self.top = self.top.next
        self._size -= 1
        return removed_item

    def peek(self):
        """Inspect the top deleted item without removing it. Time: O(1)."""
        if self.top is None:
            return None
        return self.top.item

    def display(self):
        """Return all stacked records from TOP (most recent) to BOTTOM.

        Time Complexity: O(n).
        """
        records = []
        current = self.top
        while current is not None:
            records.append(current.item)
            current = current.next
        return records
