"""F5 – Linked Queue (FIFO) for Claim Management.

Implements a Queue from scratch using linked nodes (`front` and `rear`).
Claims are processed strictly in First In, First Out (FIFO) order so the
earliest submitted claim is reviewed first.
"""


class QueueNode:
    """A single node inside the linked FIFO Queue."""

    def __init__(self, claim):
        self.claim = claim
        self.next = None


class ClaimQueue:
    """Manual FIFO Queue using a singly linked node structure."""

    def __init__(self):
        self.front = None
        self.rear = None
        self._size = 0

    def is_empty(self):
        """Return True if no claims are waiting in the queue. Time: O(1)."""
        return self.front is None

    def count(self):
        """Return total pending claims currently enqueued. Time: O(1)."""
        return self._size

    def clear(self):
        """Empty the queue completely. Time: O(1)."""
        self.front = None
        self.rear = None
        self._size = 0

    def enqueue(self, claim):
        """Add a claim request to the rear of the queue.

        Time Complexity: O(1).
        Space Complexity: O(1) extra space per node.
        """
        new_node = QueueNode(claim)
        if self.rear is None:
            self.front = new_node
            self.rear = new_node
        else:
            self.rear.next = new_node
            self.rear = new_node
        self._size += 1
        return claim

    def dequeue(self):
        """Remove and return the oldest claim from the front of the queue.

        Returns None if the queue is empty.
        Time Complexity: O(1).
        """
        if self.front is None:
            return None

        removed_claim = self.front.claim
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        self._size -= 1
        return removed_claim

    def peek(self):
        """View the next claim to be processed without removing it. Time: O(1)."""
        if self.front is None:
            return None
        return self.front.claim

    def remove_by_claim_id(self, claim_id):
        """Optional helper for keeping queue in sync if a referenced item is deleted."""
        current = self.front
        previous = None
        while current is not None:
            if current.claim.get("claim_id") == claim_id:
                if previous is None:
                    self.front = current.next
                    if self.front is None:
                        self.rear = None
                else:
                    previous.next = current.next
                    if current.next is None:
                        self.rear = previous
                self._size -= 1
                return current.claim
            previous = current
            current = current.next
        return None

    def display(self):
        """Return all pending claims in strict FIFO order (front → rear).

        Time Complexity: O(n).
        """
        items = []
        current = self.front
        while current is not None:
            items.append(current.claim)
            current = current.next
        return items
