import os
import sqlite3
from datetime import datetime


ITEM_CATEGORIES = [
    "Electronics",
    "Books & Notes",
    "ID & Documents",
    "Accessories",
    "Water Bottles & Bags",
    "Keys",
    "Stationery",
    "Lab Equipment",
    "Clothing",
    "Sports Gear",
]

CAMPUS_LOCATIONS = [
    "Central Library",
    "Engineering Block A – Room 102",
    "Engineering Block A – Seminar Hall",
    "Engineering Block B – CS Lab 1",
    "Engineering Block B – CS Lab 3",
    "Main Cafeteria",
    "Sports Complex",
    "Auditorium Lobby",
    "Admin Block Reception",
    "Academic Quad",
    "Parking Bay 2",
    "Hostel Common Room",
    "Shuttle Stop – Main Gate",
    "Physics Lab",
    "Design Studio",
]


def utc_now_str():
    """Return a clean human-readable local-style timestamp string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_connection(db_path):
    """Open a SQLite connection with row dictionary-like access and foreign keys."""
    parent = os.path.dirname(os.path.abspath(db_path))
    if parent and not os.path.exists(parent):
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path):
    """Create all required tables if they do not already exist."""
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS items (
                item_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                date TEXT NOT NULL,
                report_type TEXT NOT NULL CHECK (report_type IN ('Lost', 'Found')),
                status TEXT NOT NULL CHECK (status IN ('Open', 'Claim Pending', 'Returned', 'Deleted')),
                previous_status TEXT,
                is_deleted INTEGER NOT NULL DEFAULT 0,
                deleted_order INTEGER,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS claims (
                claim_id TEXT PRIMARY KEY,
                item_id TEXT NOT NULL,
                claimant_name TEXT NOT NULL,
                claimant_id TEXT NOT NULL,
                contact TEXT NOT NULL,
                proof_details TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('Pending', 'Approved', 'Rejected')),
                queue_seq INTEGER NOT NULL,
                submitted_at TEXT NOT NULL,
                reviewed_at TEXT,
                reviewer_note TEXT,
                FOREIGN KEY (item_id) REFERENCES items(item_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                item_id TEXT,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def row_to_dict(row):
    """Convert a sqlite3.Row into a plain Python dictionary."""
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


def fetch_item_count(db_path, include_deleted=True):
    conn = get_connection(db_path)
    try:
        if include_deleted:
            cur = conn.execute("SELECT COUNT(*) FROM items")
        else:
            cur = conn.execute("SELECT COUNT(*) FROM items WHERE is_deleted = 0")
        return cur.fetchone()[0]
    finally:
        conn.close()


def fetch_active_items(db_path):
    """Fetch all non-deleted items ordered by creation / item_id."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM items WHERE is_deleted = 0 ORDER BY item_id ASC"
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def fetch_deleted_items_ordered(db_path):
    """Fetch deleted items in ascending deleted_order so pushing yields LIFO."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM items WHERE is_deleted = 1 ORDER BY COALESCE(deleted_order, 0) ASC, item_id ASC"
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def fetch_item_by_id(db_path, item_id):
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM items WHERE item_id = ?", (item_id,)
        ).fetchone()
        return row_to_dict(row)
    finally:
        conn.close()


def generate_next_item_id(conn):
    """Generate the next sequential item ID in the format CF-1001."""
    rows = conn.execute("SELECT item_id FROM items").fetchall()
    max_num = 1000
    for r in rows:
        raw = r["item_id"]
        if raw.startswith("CF-") and raw[3:].isdigit():
            num = int(raw[3:])
            if num > max_num:
                max_num = num
    return f"CF-{max_num + 1}"


def generate_next_claim_id_and_seq(conn):
    """Generate the next claim ID (CL-2001) and FIFO queue sequence number."""
    rows = conn.execute("SELECT claim_id, queue_seq FROM claims").fetchall()
    max_num = 2000
    max_seq = 0
    for r in rows:
        raw = r["claim_id"]
        if raw.startswith("CL-") and raw[3:].isdigit():
            num = int(raw[3:])
            if num > max_num:
                max_num = num
        if r["queue_seq"] and r["queue_seq"] > max_seq:
            max_seq = r["queue_seq"]
    return f"CL-{max_num + 1}", max_seq + 1


def insert_item(db_path, data):
    """Insert a new item and return its stored dictionary."""
    now = utc_now_str()
    conn = get_connection(db_path)
    try:
        item_id = data.get("item_id") or generate_next_item_id(conn)
        item = {
            "item_id": item_id,
            "name": data["name"].strip(),
            "category": data["category"].strip(),
            "description": data["description"].strip(),
            "location": data["location"].strip(),
            "date": data["date"].strip(),
            "report_type": data["report_type"].strip(),
            "status": data.get("status", "Open"),
            "previous_status": data.get("previous_status"),
            "is_deleted": 1 if data.get("is_deleted") else 0,
            "deleted_order": data.get("deleted_order"),
            "created_at": data.get("created_at", now),
            "updated_at": data.get("updated_at", now),
        }
        conn.execute(
            """
            INSERT INTO items (
                item_id, name, category, description, location, date,
                report_type, status, previous_status, is_deleted, deleted_order,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["item_id"],
                item["name"],
                item["category"],
                item["description"],
                item["location"],
                item["date"],
                item["report_type"],
                item["status"],
                item["previous_status"],
                item["is_deleted"],
                item["deleted_order"],
                item["created_at"],
                item["updated_at"],
            ),
        )
        conn.commit()
        return item
    finally:
        conn.close()


def update_item(db_path, item_id, updates):
    """Update editable fields of an item and return the updated dictionary."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM items WHERE item_id = ?", (item_id,)
        ).fetchone()
        if row is None:
            return None

        allowed = {
            "name",
            "category",
            "description",
            "location",
            "date",
            "report_type",
            "status",
            "previous_status",
            "is_deleted",
            "deleted_order",
        }
        fields = []
        values = []
        for k, v in updates.items():
            if k in allowed:
                fields.append(f"{k} = ?")
                values.append(v.strip() if isinstance(v, str) else v)

        fields.append("updated_at = ?")
        values.append(utc_now_str())
        values.append(item_id)

        conn.execute(
            f"UPDATE items SET {', '.join(fields)} WHERE item_id = ?",
            values,
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM items WHERE item_id = ?", (item_id,)
        ).fetchone()
        return row_to_dict(updated)
    finally:
        conn.close()


def soft_delete_item(db_path, item_id):
    """Mark an item as soft-deleted and assign the next deleted_order for LIFO Undo."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM items WHERE item_id = ? AND is_deleted = 0", (item_id,)
        ).fetchone()
        if row is None:
            return None
        max_row = conn.execute(
            "SELECT COALESCE(MAX(deleted_order), 0) AS m FROM items"
        ).fetchone()
        next_order = (max_row["m"] or 0) + 1
        prev_status = row["status"]
        conn.execute(
            """
            UPDATE items
            SET is_deleted = 1,
                previous_status = ?,
                status = 'Deleted',
                deleted_order = ?,
                updated_at = ?
            WHERE item_id = ?
            """,
            (prev_status, next_order, utc_now_str(), item_id),
        )
        conn.commit()
        deleted = conn.execute(
            "SELECT * FROM items WHERE item_id = ?", (item_id,)
        ).fetchone()
        return row_to_dict(deleted)
    finally:
        conn.close()


def restore_item(db_path, item_id):
    """Restore a soft-deleted item back to its previous active status."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM items WHERE item_id = ? AND is_deleted = 1", (item_id,)
        ).fetchone()
        if row is None:
            return None
        restored_status = row["previous_status"] or "Open"
        if restored_status == "Deleted":
            restored_status = "Open"
        conn.execute(
            """
            UPDATE items
            SET is_deleted = 0,
                status = ?,
                previous_status = NULL,
                deleted_order = NULL,
                updated_at = ?
            WHERE item_id = ?
            """,
            (restored_status, utc_now_str(), item_id),
        )
        conn.commit()
        restored = conn.execute(
            "SELECT * FROM items WHERE item_id = ?", (item_id,)
        ).fetchone()
        return row_to_dict(restored)
    finally:
        conn.close()


def insert_claim(db_path, data):
    """Insert a new claim request with the next FIFO queue sequence number."""
    now = utc_now_str()
    conn = get_connection(db_path)
    try:
        claim_id, queue_seq = generate_next_claim_id_and_seq(conn)
        claim = {
            "claim_id": claim_id,
            "item_id": data["item_id"].strip(),
            "claimant_name": data["claimant_name"].strip(),
            "claimant_id": data["claimant_id"].strip(),
            "contact": data["contact"].strip(),
            "proof_details": data["proof_details"].strip(),
            "status": "Pending",
            "queue_seq": queue_seq,
            "submitted_at": data.get("submitted_at", now),
            "reviewed_at": None,
            "reviewer_note": None,
        }
        conn.execute(
            """
            INSERT INTO claims (
                claim_id, item_id, claimant_name, claimant_id, contact,
                proof_details, status, queue_seq, submitted_at, reviewed_at, reviewer_note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                claim["claim_id"],
                claim["item_id"],
                claim["claimant_name"],
                claim["claimant_id"],
                claim["contact"],
                claim["proof_details"],
                claim["status"],
                claim["queue_seq"],
                claim["submitted_at"],
                claim["reviewed_at"],
                claim["reviewer_note"],
            ),
        )
        # Mark item status as Claim Pending if currently Open
        conn.execute(
            """
            UPDATE items
            SET status = 'Claim Pending', updated_at = ?
            WHERE item_id = ? AND is_deleted = 0 AND status = 'Open'
            """,
            (now, claim["item_id"]),
        )
        conn.commit()
        return claim
    finally:
        conn.close()


def fetch_pending_claims_ordered(db_path):
    """Fetch pending claims in strict FIFO order (queue_seq ascending)."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT c.*, i.name AS item_name, i.category AS item_category,
                   i.report_type AS item_report_type, i.location AS item_location,
                   i.status AS item_status
            FROM claims c
            LEFT JOIN items i ON i.item_id = c.item_id
            WHERE c.status = 'Pending'
            ORDER BY c.queue_seq ASC
            """
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def fetch_all_claims(db_path):
    """Fetch all claims (reviewed + pending) for the management history table."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT c.*, i.name AS item_name, i.category AS item_category,
                   i.report_type AS item_report_type, i.location AS item_location,
                   i.status AS item_status
            FROM claims c
            LEFT JOIN items i ON i.item_id = c.item_id
            ORDER BY c.queue_seq DESC
            """
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def update_claim_decision(db_path, claim_id, decision, reviewer_note=""):
    """Approve or reject a claim and update its associated item status cleanly."""
    now = utc_now_str()
    conn = get_connection(db_path)
    try:
        claim_row = conn.execute(
            "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        if claim_row is None:
            return None, None
        conn.execute(
            """
            UPDATE claims
            SET status = ?, reviewed_at = ?, reviewer_note = ?
            WHERE claim_id = ?
            """,
            (decision, now, reviewer_note.strip() or None, claim_id),
        )
        item_id = claim_row["item_id"]
        if decision == "Approved":
            conn.execute(
                """
                UPDATE items
                SET status = 'Returned', updated_at = ?
                WHERE item_id = ? AND is_deleted = 0
                """,
                (now, item_id),
            )
        else:
            # Revert to Open only if no other pending claims exist for this item
            other = conn.execute(
                """
                SELECT COUNT(*) FROM claims
                WHERE item_id = ? AND status = 'Pending' AND claim_id != ?
                """,
                (item_id, claim_id),
            ).fetchone()[0]
            if other == 0:
                conn.execute(
                    """
                    UPDATE items
                    SET status = 'Open', updated_at = ?
                    WHERE item_id = ? AND is_deleted = 0 AND status = 'Claim Pending'
                    """,
                    (now, item_id),
                )
        conn.commit()
        updated_claim = conn.execute(
            "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        updated_item = conn.execute(
            "SELECT * FROM items WHERE item_id = ?", (item_id,)
        ).fetchone()
        return row_to_dict(updated_claim), row_to_dict(updated_item)
    finally:
        conn.close()


def log_activity(db_path, action, details, item_id=None):
    conn = get_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO activity_log (action, item_id, details, created_at) VALUES (?, ?, ?, ?)",
            (action, item_id, details, utc_now_str()),
        )
        conn.commit()
    finally:
        conn.close()


def fetch_recent_activity(db_path, limit=8):
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM activity_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def fetch_dashboard_counts(db_path):
    """Return quick summary counts directly from SQLite for Phase 1 / sanity checks."""
    conn = get_connection(db_path)
    try:
        total_lost = conn.execute(
            "SELECT COUNT(*) FROM items WHERE is_deleted = 0 AND report_type = 'Lost'"
        ).fetchone()[0]
        total_found = conn.execute(
            "SELECT COUNT(*) FROM items WHERE is_deleted = 0 AND report_type = 'Found'"
        ).fetchone()[0]
        pending_claims = conn.execute(
            "SELECT COUNT(*) FROM claims WHERE status = 'Pending'"
        ).fetchone()[0]
        returned_items = conn.execute(
            "SELECT COUNT(*) FROM items WHERE is_deleted = 0 AND status = 'Returned'"
        ).fetchone()[0]
        deleted_items = conn.execute(
            "SELECT COUNT(*) FROM items WHERE is_deleted = 1"
        ).fetchone()[0]
        return {
            "total_lost": total_lost,
            "total_found": total_found,
            "total_active": total_lost + total_found,
            "pending_claims": pending_claims,
            "returned_items": returned_items,
            "deleted_items": deleted_items,
        }
    finally:
        conn.close()
