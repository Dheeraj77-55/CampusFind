from dsa.undo_stack import UndoStack


def test_lifo_order_and_empty_stack():
    stack = UndoStack()
    assert stack.is_empty()
    assert stack.pop() is None
    assert stack.peek() is None

    stack.push({"item_id": "CF-1"})
    stack.push({"item_id": "CF-2"})
    stack.push({"item_id": "CF-3"})

    assert stack.count() == 3
    assert stack.peek()["item_id"] == "CF-3"
    # Display returns TOP -> BOTTOM
    assert [x["item_id"] for x in stack.display()] == ["CF-3", "CF-2", "CF-1"]

    assert stack.pop()["item_id"] == "CF-3"
    assert stack.pop()["item_id"] == "CF-2"
    assert stack.pop()["item_id"] == "CF-1"
    assert stack.is_empty()
    assert stack.pop() is None
