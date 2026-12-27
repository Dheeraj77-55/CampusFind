import os
import tempfile

import pytest

from app import create_app


@pytest.fixture
def client():
    fd, temp_db = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": temp_db,
            "AUTO_SEED": True,
            "SECRET_KEY": "test-secret",
            "REVIEWER_PASSCODE": "test-review-pin",
        }
    )
    with app.test_client() as c:
        yield c
    try:
        os.remove(temp_db)
    except OSError:
        pass


def test_all_10_pages_render_ok(client):
    routes = [
        "/",
        "/report/lost",
        "/report/found",
        "/items",
        "/search",
        "/search?mode=hash_id&q=CF-1002",
        "/search?mode=hash_id&q=CF-9999",
        "/matches",
        "/matches?show_all=1",
        "/claims",
        "/undo",
        "/performance",
        "/about",
    ]
    for route in routes:
        resp = client.get(route)
        assert resp.status_code == 200, f"Route failed: {route}"


def test_seed_count_and_full_crud_undo_sync(client):
    service = client.application.extensions["campusfind_service"]
    initial_counts = service.get_counts()
    assert initial_counts["total_active"] >= 50
    assert initial_counts["deleted_items"] == 2
    assert initial_counts["pending_claims"] == 3

    # Create a new Found item
    resp = client.post(
        "/report/found",
        data={
            "name": "Green Umbrella Demo",
            "category": "Accessories",
            "description": "Compact foldable green umbrella with wooden handle.",
            "location": "Central Library",
            "date": "2026-12-22",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Green Umbrella Demo" in resp.data

    # Verify it exists in Linked List AND Hash Table
    search_res = service.search_records("hash_name", "Green Umbrella Demo")
    assert len(search_res["results"]) == 1
    new_id = search_res["results"][0]["item_id"]

    # Edit it
    client.post(
        f"/items/{new_id}/edit",
        data={
            "name": "Dark Green Umbrella Demo",
            "category": "Accessories",
            "description": "Updated wooden handle umbrella.",
            "location": "Main Cafeteria",
            "date": "2026-12-22",
            "report_type": "Found",
            "status": "Open",
        },
        follow_redirects=True,
    )
    assert service.get_item_by_id(new_id)["name"] == "Dark Green Umbrella Demo"
    assert service.search_records("hash_name", "Green Umbrella Demo")["results"] == []
    assert len(service.search_records("hash_name", "Dark Green Umbrella Demo")["results"]) == 1

    # Delete it (must leave Linked List + Hash Table and land on TOP of Undo Stack)
    client.post(f"/items/{new_id}/delete", follow_redirects=True)
    assert service.get_item_by_id(new_id) is None
    assert service.peek_undo_top()["item_id"] == new_id

    # Undo delete (must pop LIFO top and re-insert across Linked List + Hash Tables)
    client.post("/undo/restore", follow_redirects=True)
    restored = service.get_item_by_id(new_id)
    assert restored is not None
    assert restored["name"] == "Dark Green Umbrella Demo"
    assert service.items_list.find_by_id(new_id) is not None
    assert len(service.search_records("hash_name", "Dark Green Umbrella Demo")["results"]) == 1


def test_claim_privacy_found_only_and_fifo_reviewer_approval(client):
    service = client.application.extensions["campusfind_service"]

    # 1. Public claims page must NOT expose private proof details or email
    public_resp = client.get("/claims")
    assert public_resp.status_code == 200
    assert b"Small diagonal scratch beside pairing button" not in public_resp.data
    assert b"demo904@campus.example" not in public_resp.data
    assert b"Private" in public_resp.data

    # 2. Submitting a claim for a Lost item must be rejected (F5: found items only)
    bad_claim = client.post(
        "/claims",
        data={
            "item_id": "CF-1001",  # Lost item
            "claimant_name": "Test User",
            "claimant_id": "CU23CS998",
            "contact": "test@campus.example",
            "proof_details": "Attempting to claim a lost report instead of found item.",
        },
        follow_redirects=True,
    )
    assert b"only be submitted for Found items" in bad_claim.data

    # 3. Unauthorized approve/reject attempt must be blocked
    pending_before = service.get_pending_claims()
    assert len(pending_before) == 3
    first_claim = pending_before[0]
    second_claim = pending_before[1]
    unauth = client.post("/claims/process", data={"decision": "Approved"}, follow_redirects=True)
    assert b"Only an authorized reviewer" in unauth.data
    assert len(service.get_pending_claims()) == 3

    # 4. Wrong passcode must not unlock reviewer mode
    wrong = client.post("/claims/reviewer-login", data={"passcode": "wrong"}, follow_redirects=True)
    assert b"Incorrect reviewer passcode" in wrong.data

    # 5. Correct passcode unlocks private verification details and FIFO controls
    ok_login = client.post("/claims/reviewer-login", data={"passcode": "test-review-pin"}, follow_redirects=True)
    assert b"Small diagonal scratch beside pairing button" in ok_login.data

    # Reject first claim -> item must NOT be marked Returned
    client.post("/claims/process", data={"decision": "Rejected", "reviewer_note": "Insufficient proof"}, follow_redirects=True)
    item_after_reject = service.get_item_by_id(first_claim["item_id"])
    assert item_after_reject["status"] != "Returned"

    # Next claim at FRONT must be the second claim (FIFO)
    assert service.get_pending_claims()[0]["claim_id"] == second_claim["claim_id"]

    # Approve second claim -> item MUST be marked Returned
    client.post("/claims/process", data={"decision": "Approved", "reviewer_note": "Verified"}, follow_redirects=True)
    item_after_approve = service.get_item_by_id(second_claim["item_id"])
    assert item_after_approve["status"] == "Returned"
