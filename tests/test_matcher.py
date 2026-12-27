from dsa.matcher import PotentialMatcher


def test_matcher_ranks_strong_candidates_and_explains_reasons():
    matcher = PotentialMatcher()
    found_strong = {
        "item_id": "CF-F1",
        "name": "Wireless Earbuds Case",
        "category": "Electronics",
        "location": "Central Library",
        "date": "2026-12-11",
        "report_type": "Found",
        "status": "Open",
    }
    found_weak = {
        "item_id": "CF-F2",
        "name": "Power Bank",
        "category": "Electronics",
        "location": "Main Cafeteria",
        "date": "2026-12-25",
        "report_type": "Found",
        "status": "Open",
    }
    found_returned = {
        "item_id": "CF-F3",
        "name": "Wireless Earbuds Case",
        "category": "Electronics",
        "location": "Central Library",
        "date": "2026-12-10",
        "report_type": "Found",
        "status": "Returned",
    }
    matcher.index_found_item(found_strong)
    matcher.index_found_item(found_weak)
    matcher.index_found_item(found_returned)

    lost = {
        "item_id": "CF-L1",
        "name": "Wireless Earbuds Case",
        "category": "Electronics",
        "location": "Central Library",
        "date": "2026-12-10",
        "report_type": "Lost",
        "status": "Open",
    }
    suggestions = matcher.suggest_for_lost_item(lost)
    assert len(suggestions) == 1
    assert suggestions[0]["found_item"]["item_id"] == "CF-F1"
    assert suggestions[0]["score"] == 100
    assert any("category" in r.lower() for r in suggestions[0]["reasons"])
    assert any("name" in r.lower() for r in suggestions[0]["reasons"])
    assert "does not prove ownership" in suggestions[0]["disclaimer"].lower()


def test_matcher_no_match_case():
    matcher = PotentialMatcher()
    matcher.index_found_item(
        {
            "item_id": "CF-F10",
            "name": "Bicycle Key",
            "category": "Keys",
            "location": "Parking Bay 2",
            "date": "2026-12-15",
            "report_type": "Found",
            "status": "Open",
        }
    )
    lost_unrelated = {
        "item_id": "CF-L10",
        "name": "Digital Voice Recorder",
        "category": "Electronics",
        "location": "Auditorium Lobby",
        "date": "2026-12-01",
        "report_type": "Lost",
        "status": "Open",
    }
    assert matcher.suggest_for_lost_item(lost_unrelated) == []
