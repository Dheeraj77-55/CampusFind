from dsa.sorting import bubble_sort, compare_sorts, insertion_sort


SAMPLE = [
    {"item_id": "1", "name": "Wallet", "date": "2026-12-12"},
    {"item_id": "2", "name": "Adapter", "date": "2026-12-03"},
    {"item_id": "3", "name": "Notebook", "date": "2026-12-19"},
    {"item_id": "4", "name": "bottle", "date": "2026-12-01"},
    {"item_id": "5", "name": "Charger", "date": "2026-12-08"},
]


def test_bubble_and_insertion_sort_by_name():
    b_res = bubble_sort(SAMPLE, sort_by="name")
    i_res = insertion_sort(SAMPLE, sort_by="name")

    expected = ["Adapter", "bottle", "Charger", "Notebook", "Wallet"]
    assert [x["name"] for x in b_res["items"]] == expected
    assert [x["name"] for x in i_res["items"]] == expected
    assert b_res["comparisons"] > 0
    assert i_res["comparisons"] > 0
    # Original list must not be mutated
    assert SAMPLE[0]["name"] == "Wallet"


def test_sort_by_date_asc_and_desc():
    comp = compare_sorts(SAMPLE, sort_by="date", reverse=False)
    asc_dates = ["2026-12-01", "2026-12-03", "2026-12-08", "2026-12-12", "2026-12-19"]
    assert [x["date"] for x in comp["bubble"]["items"]] == asc_dates
    assert [x["date"] for x in comp["insertion"]["items"]] == asc_dates

    desc_dates = list(reversed(asc_dates))
    assert [x["date"] for x in bubble_sort(SAMPLE, sort_by="date", reverse=True)["items"]] == desc_dates
    assert [x["date"] for x in insertion_sort(SAMPLE, sort_by="date", reverse=True)["items"]] == desc_dates


def test_empty_and_already_sorted_edge_cases():
    assert bubble_sort([], sort_by="name")["items"] == []
    assert insertion_sort([], sort_by="name")["items"] == []

    already = [{"name": "Alpha"}, {"name": "Beta"}, {"name": "Gamma"}]
    b = bubble_sort(already, sort_by="name")
    i = insertion_sort(already, sort_by="name")
    assert b["moves"] == 0
    assert i["moves"] == 0
    # Early exit lets Bubble Sort finish in n-1 comparisons
    assert b["comparisons"] == 2
    assert i["comparisons"] == 2
