from dsa.search_and_hash import (
    HashTable,
    MultiValueHashTable,
    linear_search_by_category,
    linear_search_by_name,
)


def test_linear_search_name_and_category():
    items = [
        {"item_id": "1", "name": "Black Water Bottle", "category": "Water Bottles & Bags"},
        {"item_id": "2", "name": "Casio Scientific Calculator", "category": "Electronics"},
        {"item_id": "3", "name": "Black Water Bottle", "category": "Water Bottles & Bags"},
    ]
    res, comps, _ = linear_search_by_name(items, "water bottle")
    assert len(res) == 2
    assert comps == 3

    cat_res, cat_comps, _ = linear_search_by_category(items, "electronics")
    assert len(cat_res) == 1
    assert cat_res[0]["item_id"] == "2"
    assert cat_comps == 3

    miss, _, _ = linear_search_by_name(items, "nonexistent widget")
    assert miss == []


def test_hash_table_collisions_update_delete_and_missing():
    # Capacity 2 forces guaranteed collisions via separate chaining
    ht = HashTable(capacity=2)
    keys = ["CF-1001", "CF-1002", "CF-1003", "CF-1004", "CF-1005"]
    for idx, k in enumerate(keys):
        assert ht.insert(k, {"item_id": k, "idx": idx}) is True

    stats = ht.collision_stats()
    assert stats["total_entries"] == 5
    assert stats["collisions"] >= 3

    # Exact lookup (case-insensitive normalization)
    val, comps = ht.search("  cf-1003 ")
    assert val is not None and val["idx"] == 2
    assert comps >= 1

    # Update existing key should not increase size
    assert ht.insert("CF-1003", {"item_id": "CF-1003", "idx": 99}) is False
    assert ht.count() == 5
    assert ht.search("CF-1003")[0]["idx"] == 99

    # Missing key handling
    missing_val, _ = ht.search("CF-9999")
    assert missing_val is None

    # Delete key in chain
    assert ht.delete("CF-1003") is True
    assert ht.delete("CF-1003") is False
    assert ht.search("CF-1003")[0] is None
    assert ht.count() == 4
    # Other colliding keys must remain intact
    assert ht.search("CF-1001")[0]["idx"] == 0
    assert ht.search("CF-1005")[0]["idx"] == 4


def test_multi_value_hash_table_duplicate_names():
    mt = MultiValueHashTable(capacity=5)
    mt.insert("Black Water Bottle", "CF-1", {"item_id": "CF-1", "loc": "Gym"})
    mt.insert("black water bottle", "CF-2", {"item_id": "CF-2", "loc": "Library"})
    mt.insert("USB Flash Drive", "CF-3", {"item_id": "CF-3", "loc": "Lab"})

    matches, _ = mt.search_all("  BLACK  water   bottle ")
    assert {m["item_id"] for m in matches} == {"CF-1", "CF-2"}

    assert mt.delete("Black Water Bottle", "CF-1") is True
    remaining, _ = mt.search_all("Black Water Bottle")
    assert [m["item_id"] for m in remaining] == ["CF-2"]

    empty, _ = mt.search_all("Missing Item")
    assert empty == []
