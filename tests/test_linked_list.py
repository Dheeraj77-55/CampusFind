from dsa.linked_list import SinglyLinkedList


def _item(item_id, name="Test Item"):
    return {"item_id": item_id, "name": name, "category": "Electronics"}


def test_insert_traverse_and_count():
    ll = SinglyLinkedList()
    assert ll.is_empty()
    assert ll.count() == 0

    ll.insert(_item("CF-1", "Mouse"))
    ll.insert(_item("CF-2", "Keyboard"))
    ll.insert(_item("CF-3", "Monitor"))

    assert not ll.is_empty()
    assert ll.count() == 3
    assert [x["item_id"] for x in ll.display()] == ["CF-1", "CF-2", "CF-3"]


def test_update_and_find():
    ll = SinglyLinkedList()
    ll.insert(_item("CF-1", "Old Name"))
    assert ll.find_by_id("CF-1")["name"] == "Old Name"
    assert ll.update("CF-1", _item("CF-1", "New Name")) is True
    assert ll.find_by_id("CF-1")["name"] == "New Name"
    assert ll.update("CF-999", _item("CF-999", "Ghost")) is False


def test_delete_head_middle_tail_and_missing():
    ll = SinglyLinkedList()
    assert ll.delete("CF-1") is None  # empty list

    ll.insert(_item("CF-1"))
    ll.insert(_item("CF-2"))
    ll.insert(_item("CF-3"))
    ll.insert(_item("CF-4"))

    # Middle delete
    assert ll.delete("CF-2")["item_id"] == "CF-2"
    # Head delete
    assert ll.delete("CF-1")["item_id"] == "CF-1"
    # Tail delete
    assert ll.delete("CF-4")["item_id"] == "CF-4"
    # Missing delete
    assert ll.delete("CF-404") is None

    assert [x["item_id"] for x in ll.traverse()] == ["CF-3"]
    assert ll.count() == 1
    assert ll.head.item["item_id"] == "CF-3"
    assert ll.tail.item["item_id"] == "CF-3"

    # Delete final remaining node
    ll.delete("CF-3")
    assert ll.is_empty()
    assert ll.head is None
    assert ll.tail is None
