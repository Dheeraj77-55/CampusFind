"""CampusFind Service Layer – Synchronizes SQLite with all custom DSA structures.

On startup (`sync_from_database`), all active records are loaded from SQLite into:
- F1: SinglyLinkedList (`items_list`)
- F2: HashTable by Item ID (`id_table`)
- F2: MultiValueHashTable by normalized item name (`name_table`)
- F4: PotentialMatcher category-indexed Hash Table for Found items (`matcher`)
- F5: ClaimQueue (linked FIFO queue of pending claims)
- F6: UndoStack (linked LIFO stack of soft-deleted items)

Every mutation updates SQLite FIRST, then updates the in-memory DSA structures
under a thread-safe reentrant lock so disk and memory stay consistent.
"""

import threading

from database.db import (
    fetch_active_items,
    fetch_all_claims,
    fetch_deleted_items_ordered,
    fetch_pending_claims_ordered,
    fetch_recent_activity,
    init_db,
    insert_claim,
    insert_item,
    log_activity,
    restore_item,
    soft_delete_item,
    update_claim_decision,
    update_item,
)
from database.seed_data import seed_database_if_empty
from dsa.claim_queue import ClaimQueue
from dsa.linked_list import SinglyLinkedList
from dsa.matcher import PotentialMatcher
from dsa.performance import COMPLEXITY_SUMMARY, run_benchmarks
from dsa.search_and_hash import (
    HashTable,
    MultiValueHashTable,
    linear_search_by_category,
    linear_search_by_name,
    normalize_text,
)
from dsa.sorting import compare_sorts
from dsa.undo_stack import UndoStack


class CampusFindService:
    """Single source of coordination between SQLite and custom Python DSA."""

    def __init__(self, db_path, auto_seed=True):
        self.db_path = db_path
        self.lock = threading.RLock()

        # F1: Active items Singly Linked List
        self.items_list = SinglyLinkedList()

        # F2: Custom Hash Tables (separate chaining)
        self.id_table = HashTable(capacity=47)
        self.name_table = MultiValueHashTable(capacity=47)

        # F4: Category-indexed Found items Hash Table matcher
        self.matcher = PotentialMatcher(capacity=23)

        # F5: Linked FIFO Claim Queue
        self.claim_queue = ClaimQueue()

        # F6: Linked LIFO Undo Stack for deleted records
        self.undo_stack = UndoStack()

        # Initialize schema, seed synthetic records if empty, and load into DSA
        init_db(self.db_path)
        if auto_seed:
            seed_database_if_empty(self.db_path)
        self.sync_from_database()

    def sync_from_database(self):
        """Rebuild all in-memory custom DSA structures from SQLite."""
        with self.lock:
            self.items_list.clear()
            self.id_table.clear()
            self.name_table.clear()
            self.matcher.clear()
            self.claim_queue.clear()
            self.undo_stack.clear()

            # Load active items (F1, F2, F4)
            active_items = fetch_active_items(self.db_path)
            for item in active_items:
                self.items_list.insert(item)
                self.id_table.insert(item["item_id"], item)
                self.name_table.insert(item["name"], item["item_id"], item)
                if item["report_type"] == "Found":
                    self.matcher.index_found_item(item)

            # Load pending claims in strict FIFO sequence (F5)
            pending_claims = fetch_pending_claims_ordered(self.db_path)
            for claim in pending_claims:
                self.claim_queue.enqueue(claim)

            # Load deleted items in ascending order so top of stack is most recent (F6)
            deleted_items = fetch_deleted_items_ordered(self.db_path)
            for item in deleted_items:
                self.undo_stack.push(item)

    # ------------------------------------------------------------------
    # Dashboard & Counts (computed from live custom DSA structures!)
    # ------------------------------------------------------------------
    def get_counts(self):
        with self.lock:
            items = self.items_list.traverse()
            total_lost = 0
            total_found = 0
            returned_items = 0
            for item in items:
                if item.get("report_type") == "Lost":
                    total_lost += 1
                elif item.get("report_type") == "Found":
                    total_found += 1
                if item.get("status") == "Returned":
                    returned_items += 1
            return {
                "total_lost": total_lost,
                "total_found": total_found,
                "total_active": self.items_list.count(),
                "pending_claims": self.claim_queue.count(),
                "returned_items": returned_items,
                "deleted_items": self.undo_stack.count(),
            }

    def get_recent_activity(self, limit=8):
        return fetch_recent_activity(self.db_path, limit=limit)

    def get_dsa_health(self):
        """Return live node counts and hash collision diagnostics."""
        with self.lock:
            return {
                "linked_list_count": self.items_list.count(),
                "id_hash_stats": self.id_table.collision_stats(),
                "name_hash_count": self.name_table.count(),
                "found_category_count": self.matcher.found_by_category.count(),
                "claim_queue_count": self.claim_queue.count(),
                "undo_stack_count": self.undo_stack.count(),
            }

    # ------------------------------------------------------------------
    # F1: Item Management (Create / Read / Update / Delete)
    # ------------------------------------------------------------------
    def get_all_items(self):
        """Traverse the Singly Linked List to retrieve all active items."""
        with self.lock:
            return self.items_list.traverse()

    def get_item_by_id(self, item_id):
        """Exact O(1)-avg lookup via the custom ID Hash Table."""
        with self.lock:
            value, _comparisons = self.id_table.search(item_id)
            return value

    def create_item(self, data):
        """Insert a new Lost or Found item into SQLite and all DSA structures."""
        with self.lock:
            created = insert_item(self.db_path, data)
            self.items_list.insert(created)
            self.id_table.insert(created["item_id"], created)
            self.name_table.insert(created["name"], created["item_id"], created)
            if created["report_type"] == "Found":
                self.matcher.index_found_item(created)
            log_activity(
                self.db_path,
                "Report",
                f"{created['report_type']}: {created['name']} at {created['location']}.",
                created["item_id"],
            )
            return created

    def edit_item(self, item_id, updates):
        """Update an item in SQLite, Linked List, Hash Tables, and Category Index."""
        with self.lock:
            old_item, _ = self.id_table.search(item_id)
            if old_item is None:
                return None

            updated = update_item(self.db_path, item_id, updates)
            if updated is None:
                return None

            # Update Singly Linked List node (F1)
            self.items_list.update(item_id, updated)

            # Update ID Hash Table (F2)
            self.id_table.insert(updated["item_id"], updated)

            # Update Name Hash Table (remove old key if name changed) (F2)
            if normalize_text(old_item["name"]) != normalize_text(updated["name"]):
                self.name_table.delete(old_item["name"], item_id)
            self.name_table.insert(updated["name"], item_id, updated)

            # Update Category Hash Table matcher (F4)
            if old_item["report_type"] == "Found":
                self.matcher.remove_found_item(old_item)
            if updated["report_type"] == "Found" and updated["status"] != "Returned":
                self.matcher.index_found_item(updated)

            log_activity(
                self.db_path,
                "Update",
                f"Updated details for {updated['name']}.",
                item_id,
            )
            return updated

    def delete_item(self, item_id):
        """Soft-delete in SQLite, remove from active DSA, push onto Undo Stack (F6)."""
        with self.lock:
            deleted_row = soft_delete_item(self.db_path, item_id)
            if deleted_row is None:
                return None

            # Remove from Singly Linked List (F1)
            removed = self.items_list.delete(item_id)

            # Remove from Hash Tables (F2)
            self.id_table.delete(item_id)
            if removed is not None:
                self.name_table.delete(removed["name"], item_id)
                if removed["report_type"] == "Found":
                    self.matcher.remove_found_item(removed)
            else:
                self.name_table.delete(deleted_row["name"], item_id)
                if deleted_row["report_type"] == "Found":
                    self.matcher.remove_found_item(deleted_row)

            # Push onto LIFO Undo Stack (F6)
            self.undo_stack.push(deleted_row)

            # Remove any pending claim for this item from the live queue display
            pending_in_q = self.claim_queue.display()
            for cl in pending_in_q:
                if cl.get("item_id") == item_id:
                    self.claim_queue.remove_by_claim_id(cl["claim_id"])

            log_activity(
                self.db_path,
                "Delete",
                f"Moved {deleted_row['name']} to Undo Stack (LIFO).",
                item_id,
            )
            return deleted_row

    # ------------------------------------------------------------------
    # F2: Linear Search & Custom Hash Table Lookup
    # ------------------------------------------------------------------
    def search_records(self, mode, query):
        """Perform search using either Linear Search or custom Hash Table lookup."""
        with self.lock:
            items = self.items_list.traverse()
            query_clean = (query or "").strip()

            if mode == "linear_name":
                results, comps, elapsed_ms = linear_search_by_name(items, query_clean)
                method_label = "Linear Search by Item Name"
                complexity = "O(n)"
            elif mode == "linear_category":
                results, comps, elapsed_ms = linear_search_by_category(items, query_clean)
                method_label = "Linear Search by Category"
                complexity = "O(n)"
            elif mode == "hash_id":
                found, comps, elapsed_ms = self.id_table.search_with_timing(query_clean)
                results = [found] if found is not None else []
                method_label = "Custom Hash Table Lookup by Item ID"
                complexity = "O(1) avg (separate chaining)"
            elif mode == "hash_name":
                results, comps, elapsed_ms = self.name_table.search_all_with_timing(query_clean)
                method_label = "Custom Hash Table Lookup by Exact Normalized Name"
                complexity = "O(1) avg (separate chaining)"
            else:
                results, comps, elapsed_ms = [], 0, 0.0
                method_label = "Unknown Method"
                complexity = "—"

            return {
                "mode": mode,
                "query": query_clean,
                "method_label": method_label,
                "complexity": complexity,
                "results": results,
                "comparisons": comps,
                "elapsed_ms": round(elapsed_ms, 5),
                "hash_stats": self.id_table.collision_stats() if mode == "hash_id" else self._name_table_stats(),
            }

    def _name_table_stats(self):
        used = 0
        collisions = 0
        max_chain = 0
        for head in self.name_table.buckets:
            chain_len = 0
            cur = head
            while cur is not None:
                chain_len += 1
                cur = cur.next
            if chain_len > 0:
                used += 1
                if chain_len > 1:
                    collisions += chain_len - 1
                if chain_len > max_chain:
                    max_chain = chain_len
        return {
            "capacity": self.name_table.capacity,
            "total_entries": self.name_table.count(),
            "used_buckets": used,
            "collisions": collisions,
            "max_chain_length": max_chain,
        }

    # ------------------------------------------------------------------
    # F3: Manual Filtering + Bubble Sort & Insertion Sort Comparison
    # ------------------------------------------------------------------
    def list_items_filtered_and_sorted(self, category="", status="", report_type="", sort_by="name", algorithm="insertion", reverse=False):
        """Filter Linked List records manually and sort using Bubble/Insertion Sort."""
        with self.lock:
            all_items = self.items_list.traverse()
            filtered = []
            for item in all_items:
                if category and normalize_text(item["category"]) != normalize_text(category):
                    continue
                if status and normalize_text(item["status"]) != normalize_text(status):
                    continue
                if report_type and normalize_text(item["report_type"]) != normalize_text(report_type):
                    continue
                filtered.append(item)

            comparison = compare_sorts(filtered, sort_by=sort_by, reverse=reverse)
            chosen = comparison["bubble"] if algorithm == "bubble" else comparison["insertion"]
            return {
                "items": chosen["items"],
                "chosen_algorithm": chosen["algorithm"],
                "comparison": comparison,
                "total_active": len(all_items),
                "filtered_count": len(filtered),
            }

    # ------------------------------------------------------------------
    # F4: Potential Item Matching Suggestions
    # ------------------------------------------------------------------
    def get_match_suggestions_for_item(self, item_id):
        with self.lock:
            item, _ = self.id_table.search(item_id)
            if item is None or item.get("report_type") != "Lost":
                return None, []
            return item, self.matcher.suggest_for_lost_item(item)

    def get_all_match_suggestions(self):
        with self.lock:
            active_items = self.items_list.traverse()
            lost_items = []
            for item in active_items:
                if item.get("report_type") == "Lost" and item.get("status") != "Returned":
                    lost_items.append(item)
            return self.matcher.build_all_suggestions(lost_items)

    # ------------------------------------------------------------------
    # F5: Linked Queue (FIFO) Claim Management
    # ------------------------------------------------------------------
    def get_pending_claims(self):
        """Display pending claims in strict FIFO order from the custom Queue."""
        with self.lock:
            return self.claim_queue.display()

    def get_all_claims(self):
        return fetch_all_claims(self.db_path)

    def get_claimable_items(self):
        """Return active Found items that are not yet Returned (per F5)."""
        with self.lock:
            result = []
            for item in self.items_list.traverse():
                if item.get("report_type") == "Found" and item.get("status") != "Returned":
                    result.append(item)
            return result

    def submit_claim(self, item_id, claimant_name, claimant_id, contact, proof_details):
        """Submit a new claim request for a Found item and enqueue it at the rear (F5)."""
        with self.lock:
            item, _ = self.id_table.search(item_id)
            if item is None:
                return None, "Selected item was not found among active records."
            if item.get("report_type") != "Found":
                return None, "Claims can only be submitted for Found items."
            if item.get("status") == "Returned":
                return None, "This item has already been marked as Returned."

            claim = insert_claim(
                self.db_path,
                {
                    "item_id": item_id,
                    "claimant_name": claimant_name,
                    "claimant_id": claimant_id,
                    "contact": contact,
                    "proof_details": proof_details,
                },
            )
            # Attach display fields for immediate queue rendering
            claim["item_name"] = item["name"]
            claim["item_category"] = item["category"]
            claim["item_report_type"] = item["report_type"]
            claim["item_location"] = item["location"]
            claim["item_status"] = "Claim Pending"

            # Enqueue at rear (F5)
            self.claim_queue.enqueue(claim)

            # Reflect 'Claim Pending' status in Linked List, Hash Tables & Matcher
            if item.get("status") == "Open":
                updated_item = dict(item)
                updated_item["status"] = "Claim Pending"
                self.items_list.update(item_id, updated_item)
                self.id_table.insert(item_id, updated_item)
                self.name_table.insert(updated_item["name"], item_id, updated_item)
                if updated_item["report_type"] == "Found":
                    self.matcher.index_found_item(updated_item)

            log_activity(
                self.db_path,
                "Claim",
                f"Enqueued {claim['claim_id']} by {claimant_name} for {item['name']}.",
                item_id,
            )
            return claim, None

    def process_next_claim(self, decision, reviewer_note=""):
        """Dequeue the FRONT claim strictly in FIFO order and approve or reject it."""
        with self.lock:
            if decision not in ("Approved", "Rejected"):
                return None, "Invalid reviewer decision."

            front_claim = self.claim_queue.dequeue()
            if front_claim is None:
                return None, "The claim queue is currently empty."

            updated_claim, updated_item = update_claim_decision(
                self.db_path,
                front_claim["claim_id"],
                decision,
                reviewer_note=reviewer_note,
            )
            if updated_item is not None and not updated_item.get("is_deleted"):
                # Synchronize Linked List, Hash Tables, and Matcher
                item_id = updated_item["item_id"]
                self.items_list.update(item_id, updated_item)
                self.id_table.insert(item_id, updated_item)
                self.name_table.insert(updated_item["name"], item_id, updated_item)
                if updated_item["report_type"] == "Found":
                    if updated_item["status"] == "Returned":
                        self.matcher.remove_found_item(updated_item)
                    else:
                        self.matcher.index_found_item(updated_item)

            action_label = "Approved" if decision == "Approved" else "Rejected"
            log_activity(
                self.db_path,
                f"Claim {action_label}",
                f"{action_label} {front_claim['claim_id']} (FIFO front)"
                + (" — item marked Returned." if decision == "Approved" else "."),
                front_claim["item_id"],
            )
            return updated_claim, None

    # ------------------------------------------------------------------
    # F6: Custom Stack (LIFO) Undo Deleted Items
    # ------------------------------------------------------------------
    def get_undo_stack_items(self):
        """Return deleted items from TOP (most recently deleted) to BOTTOM."""
        with self.lock:
            return self.undo_stack.display()

    def peek_undo_top(self):
        with self.lock:
            return self.undo_stack.peek()

    def undo_last_delete(self):
        """Pop the most recently deleted item (LIFO) and restore across all structures."""
        with self.lock:
            top_item = self.undo_stack.pop()
            if top_item is None:
                return None

            restored = restore_item(self.db_path, top_item["item_id"])
            if restored is None:
                return None

            # Re-insert into Linked List (F1), Hash Tables (F2), Category Index (F4)
            self.items_list.insert(restored)
            self.id_table.insert(restored["item_id"], restored)
            self.name_table.insert(restored["name"], restored["item_id"], restored)
            if restored["report_type"] == "Found" and restored["status"] != "Returned":
                self.matcher.index_found_item(restored)

            # Re-sync pending claims queue in case the restored item had pending claims
            self.claim_queue.clear()
            for claim in fetch_pending_claims_ordered(self.db_path):
                self.claim_queue.enqueue(claim)

            log_activity(
                self.db_path,
                "Undo Delete",
                f"Restored {restored['name']} ({restored['item_id']}) from Undo Stack (LIFO).",
                restored["item_id"],
            )
            return restored

    # ------------------------------------------------------------------
    # F7: Performance Benchmarks
    # ------------------------------------------------------------------
    def get_performance_benchmarks(self):
        return run_benchmarks()

    def get_complexity_summary(self):
        return COMPLEXITY_SUMMARY
