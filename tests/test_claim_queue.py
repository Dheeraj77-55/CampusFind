from dsa.claim_queue import ClaimQueue


def test_fifo_order_and_empty_queue():
    q = ClaimQueue()
    assert q.is_empty()
    assert q.dequeue() is None
    assert q.peek() is None

    q.enqueue({"claim_id": "CL-1", "claimant": "First"})
    q.enqueue({"claim_id": "CL-2", "claimant": "Second"})
    q.enqueue({"claim_id": "CL-3", "claimant": "Third"})

    assert q.count() == 3
    assert q.peek()["claim_id"] == "CL-1"
    assert [c["claim_id"] for c in q.display()] == ["CL-1", "CL-2", "CL-3"]

    assert q.dequeue()["claim_id"] == "CL-1"
    assert q.dequeue()["claim_id"] == "CL-2"
    assert q.dequeue()["claim_id"] == "CL-3"
    assert q.is_empty()
    assert q.dequeue() is None
