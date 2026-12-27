"""Synthetic campus seed dataset for CampusFind.

Contains 60 completely fictional campus lost & found records with zero real
student personal information. Designed specifically to demonstrate:
- Duplicate item names (e.g., 'Black Water Bottle', 'USB Flash Drive', 'Casio Calculator')
- Multiple categories and campus locations
- Strong potential matches (Lost <-> Found pairs)
- No-match items (to verify unsuccessful match/search messaging)
- Sample pending, approved, and rejected claims (FIFO queue demonstration)
- Recently soft-deleted items (LIFO Undo stack demonstration)
"""

from database.db import (
    fetch_item_count,
    insert_claim,
    insert_item,
    log_activity,
    update_claim_decision,
)


SYNTHETIC_ITEMS = [
    # --- Electronics (paired Lost/Found + duplicates + no-match) ---
    ("CF-1001", "Wireless Earbuds Case", "Electronics", "Matte white charging case with a small scratch near the hinge.", "Central Library", "2026-12-10", "Lost", "Open"),
    ("CF-1002", "Wireless Earbuds Case", "Electronics", "White wireless earbud charging case found near reading desk 14.", "Central Library", "2026-12-11", "Found", "Open"),
    ("CF-1003", "USB Flash Drive", "Electronics", "32GB silver metal USB drive with a blue lanyard loop.", "Engineering Block B – CS Lab 1", "2026-12-08", "Lost", "Open"),
    ("CF-1004", "USB Flash Drive", "Electronics", "Silver 32GB pen drive picked up beside workstation #12.", "Engineering Block B – CS Lab 1", "2026-12-08", "Found", "Open"),
    ("CF-1005", "USB Flash Drive", "Electronics", "64GB matte black flash drive labelled DSA Notes.", "Engineering Block B – CS Lab 3", "2026-12-14", "Found", "Open"),
    ("CF-1006", "Casio Scientific Calculator", "Electronics", "FX-991EX calculator with protective slide cover.", "Engineering Block A – Room 102", "2026-12-05", "Lost", "Open"),
    ("CF-1007", "Casio Scientific Calculator", "Electronics", "Black FX-991EX calculator left on the second row bench.", "Engineering Block A – Room 102", "2026-12-06", "Found", "Open"),
    ("CF-1008", "Laptop Charger 65W", "Electronics", "Black USB-C laptop power adapter with velcro strap.", "Engineering Block A – Seminar Hall", "2026-12-12", "Lost", "Open"),
    ("CF-1009", "USB-C Laptop Charger", "Electronics", "65W black Type-C power brick found near podium plug.", "Engineering Block A – Seminar Hall", "2026-12-12", "Found", "Open"),
    ("CF-1010", "Blue Power Bank", "Electronics", "10000mAh navy blue portable charger, lightly worn.", "Main Cafeteria", "2026-12-15", "Found", "Open"),
    ("CF-1011", "Wired Headphones", "Electronics", "Over-ear charcoal wired headphones with coiled cable.", "Hostel Common Room", "2026-12-09", "Lost", "Open"),
    ("CF-1012", "Digital Voice Recorder", "Electronics", "Compact black handheld recorder used for lecture notes.", "Auditorium Lobby", "2026-12-01", "Lost", "Open"),  # Intentional no-match

    # --- Water Bottles & Bags ---
    ("CF-1013", "Black Water Bottle", "Water Bottles & Bags", "750ml matte black steel flask with minor dent on base.", "Sports Complex", "2026-12-07", "Lost", "Open"),
    ("CF-1014", "Black Water Bottle", "Water Bottles & Bags", "Insulated black metal bottle found by the badminton courts.", "Sports Complex", "2026-12-08", "Found", "Open"),
    ("CF-1015", "Black Water Bottle", "Water Bottles & Bags", "Matte black steel bottle with blue flip cap.", "Main Cafeteria", "2026-12-16", "Found", "Open"),
    ("CF-1016", "Navy Backpack", "Water Bottles & Bags", "Canvas laptop backpack with brass zipper pulls.", "Shuttle Stop – Main Gate", "2026-12-13", "Lost", "Open"),
    ("CF-1017", "Navy Laptop Backpack", "Water Bottles & Bags", "Blue canvas backpack left on bench near main gate shuttle.", "Shuttle Stop – Main Gate", "2026-12-13", "Found", "Open"),
    ("CF-1018", "Tote Bag Olive Green", "Water Bottles & Bags", "Cotton tote bag printed with a geometric grid.", "Central Library", "2026-12-18", "Found", "Open"),
    ("CF-1019", "Red Insulated Bottle", "Water Bottles & Bags", "500ml crimson bottle with silver screw lid.", "Academic Quad", "2026-12-04", "Lost", "Returned"),
    ("CF-1020", "Clear Sports Bottle", "Water Bottles & Bags", "Translucent 1L bottle with measurement markings.", "Sports Complex", "2026-12-19", "Found", "Open"),

    # --- Books & Notes ---
    ("CF-1021", "DSA Spiral Notebook", "Books & Notes", "Blue cover spiral notebook containing linked list & tree notes.", "Engineering Block B – CS Lab 1", "2026-12-11", "Lost", "Open"),
    ("CF-1022", "DSA Notebook", "Books & Notes", "Spiral bound blue notebook with algorithm diagrams inside.", "Engineering Block B – CS Lab 1", "2026-12-12", "Found", "Open"),
    ("CF-1023", "Operating Systems Textbook", "Books & Notes", "Paperback textbook with yellow sticky tabs on chapters 3–5.", "Central Library", "2026-12-06", "Lost", "Open"),
    ("CF-1024", "Operating Systems Book", "Books & Notes", "Paperback OS textbook with yellow page flags.", "Central Library", "2026-12-07", "Found", "Open"),
    ("CF-1025", "Discrete Math Workbook", "Books & Notes", "A4 green workbook with solved graph theory exercises.", "Engineering Block A – Room 102", "2026-12-17", "Found", "Open"),
    ("CF-1026", "Engineering Drawing Folder", "Books & Notes", "Black A3 zipper folder with grid sheets inside.", "Design Studio", "2026-12-03", "Lost", "Open"),
    ("CF-1027", "Algorithm Reference Binder", "Books & Notes", "Gray ring binder holding printed complexity tables.", "Engineering Block B – CS Lab 3", "2026-12-20", "Found", "Open"),
    ("CF-1028", "Python Quick Reference", "Books & Notes", "Pocket-sized laminated syntax guide.", "Main Cafeteria", "2026-12-02", "Lost", "Returned"),

    # --- ID & Documents ---
    ("CF-1029", "Library Access Card", "ID & Documents", "Laminated blue plastic access card without photo details listed.", "Central Library", "2026-12-15", "Lost", "Open"),
    ("CF-1030", "Library Access Card", "ID & Documents", "Unlabelled blue library entry card found at circulation counter.", "Central Library", "2026-12-15", "Found", "Open"),
    ("CF-1031", "Bus Pass Holder", "ID & Documents", "Clear sleeve containing a transit smart card (synthetic).", "Shuttle Stop – Main Gate", "2026-12-10", "Found", "Open"),
    ("CF-1032", "Exam Hall Ticket Folder", "ID & Documents", "Transparent button envelope with blank timetable sheet.", "Admin Block Reception", "2026-12-18", "Found", "Open"),
    ("CF-1033", "Seminar Participation Certificate", "ID & Documents", "Printed certificate sleeve in navy blue folder.", "Auditorium Lobby", "2026-12-09", "Lost", "Open"),
    ("CF-1034", "Lab Manual Booklet", "ID & Documents", "Printed semester lab index booklet (blank name strip).", "Physics Lab", "2026-12-16", "Found", "Open"),

    # --- Accessories ---
    ("CF-1035", "Black Frame Spectacles", "Accessories", "Rectangular matte black eyeglasses inside a gray cloth pouch.", "Auditorium Lobby", "2026-12-14", "Lost", "Open"),
    ("CF-1036", "Spectacles in Gray Pouch", "Accessories", "Black rectangular eyeglasses found under seat row F.", "Auditorium Lobby", "2026-12-14", "Found", "Open"),
    ("CF-1037", "Silver Analog Watch", "Accessories", "Stainless steel strap watch with minimalist white dial.", "Sports Complex", "2026-12-11", "Lost", "Open"),
    ("CF-1038", "Blue Lanyard Holder", "Accessories", "Woven dark blue neck lanyard with metal swivel clip.", "Academic Quad", "2026-12-17", "Found", "Open"),
    ("CF-1039", "Black Leather Wallet", "Accessories", "Slim bifold card holder containing only transit token.", "Main Cafeteria", "2026-12-08", "Found", "Returned"),
    ("CF-1040", "Polarized Sunglasses", "Accessories", "Tortoiseshell sunglasses inside a brown hard case.", "Parking Bay 2", "2026-12-19", "Lost", "Open"),

    # --- Keys ---
    ("CF-1041", "Silver Keychain with 2 Keys", "Keys", "Two brass door keys attached to a round metal tag.", "Parking Bay 2", "2026-12-12", "Lost", "Open"),
    ("CF-1042", "Keychain with Brass Keys", "Keys", "Ring holding two brass keys and a flat silver disc.", "Parking Bay 2", "2026-12-13", "Found", "Open"),
    ("CF-1043", "Bicycle U-Lock Key", "Keys", "Single black-capped security key found near bike rack.", "Parking Bay 2", "2026-12-15", "Found", "Open"),
    ("CF-1044", "Locker Key Red Fob", "Keys", "Small silver key with a red plastic numbered fob.", "Hostel Common Room", "2026-12-16", "Lost", "Open"),
    ("CF-1045", "Cabinet Key Set", "Keys", "Three small keys on a twisted steel cable ring.", "Admin Block Reception", "2026-12-20", "Found", "Open"),

    # --- Stationery ---
    ("CF-1046", "Gray Pencil Pouch", "Stationery", "Zippered fabric pouch with geometry compass and pens.", "Engineering Block A – Room 102", "2026-12-10", "Lost", "Open"),
    ("CF-1047", "Fabric Pencil Pouch", "Stationery", "Charcoal zippered stationery pouch containing drafting pens.", "Engineering Block A – Room 102", "2026-12-11", "Found", "Open"),
    ("CF-1048", "Metal Geometry Box", "Stationery", "Brushed silver compass box missing the small ruler.", "Design Studio", "2026-12-14", "Found", "Open"),
    ("CF-1049", "Set of Highlighters", "Stationery", "Pack of four pastel highlighters held with a rubber band.", "Central Library", "2026-12-18", "Found", "Open"),

    # --- Lab Equipment ---
    ("CF-1050", "Breadboard Jumper Kit", "Lab Equipment", "Small clear organizer box with ribbon jumper wires.", "Physics Lab", "2026-12-13", "Lost", "Open"),
    ("CF-1051", "Digital Vernier Caliper", "Lab Equipment", "Black plastic case holding a 150mm digital caliper.", "Physics Lab", "2026-12-15", "Found", "Open"),
    ("CF-1052", "Safety Goggles", "Lab Equipment", "Clear protective lab glasses with adjustable blue strap.", "Physics Lab", "2026-12-09", "Found", "Open"),
    ("CF-1053", "White Lab Coat Medium", "Lab Equipment", "Cotton knee-length lab coat folded neatly on lab stool.", "Physics Lab", "2026-12-17", "Found", "Open"),

    # --- Clothing ---
    ("CF-1054", "Charcoal Zip Hoodie", "Clothing", "Medium gray cotton zip hoodie left on chair back.", "Auditorium Lobby", "2026-12-12", "Lost", "Open"),
    ("CF-1055", "Gray Zip Hoodie", "Clothing", "Medium charcoal fleece zip jacket found after evening talk.", "Auditorium Lobby", "2026-12-13", "Found", "Open"),
    ("CF-1056", "Navy Windbreaker Jacket", "Clothing", "Lightweight rain jacket folded inside side pocket.", "Academic Quad", "2026-12-19", "Found", "Open"),

    # --- Sports Gear ---
    ("CF-1057", "Badminton Racket Cover", "Sports Gear", "Black zippered single racket sleeve with shoulder strap.", "Sports Complex", "2026-12-14", "Lost", "Open"),
    ("CF-1058", "Table Tennis Paddle", "Sports Gear", "Red and black rubber paddle left near court desk.", "Sports Complex", "2026-12-18", "Found", "Open"),

    # --- Additional unique/no-match records to reach 60 active + 2 soft-deleted ---
    ("CF-1059", "Brass Sundial Keyring", "Keys", "Vintage decorative compass keyring souvenir.", "Academic Quad", "2026-11-28", "Lost", "Open"),  # Intentional no-match
    ("CF-1060", "Wooden Draft T-Square", "Lab Equipment", "60cm hardwood drafting ruler left near studio locker.", "Design Studio", "2026-12-21", "Found", "Open"),
]

# Soft-deleted records seeded so the Undo Stack starts with realistic LIFO examples
SOFT_DELETED_ITEMS = [
    ("CF-1061", "Yellow Sticky Note Pad", "Stationery", "Half-used pack of yellow notes removed as duplicate entry.", "Central Library", "2026-12-03", "Found", "Open", 1),
    ("CF-1062", "Green Plastic Ruler", "Stationery", "30cm translucent green ruler accidentally entered twice.", "Engineering Block A – Room 102", "2026-12-05", "Found", "Open", 2),
]

# Synthetic claims demonstrating FIFO pending queue + historical approved/rejected items
SYNTHETIC_CLAIMS = [
    ("CF-1019", "Aarav Rao (Demo)", "CU23CS901", "demo901@campus.example", "Described small leaf sticker on bottom edge.", "Approved", "Verified against item description."),
    ("CF-1039", "Meera Nair (Demo)", "CU23EC902", "demo902@campus.example", "Confirmed green transit token inside inner slot.", "Approved", "Returned at Admin Reception."),
    ("CF-1028", "Rohan Kulkarni (Demo)", "CU23CS903", "demo903@campus.example", "Named handwritten note on back sleeve.", "Rejected", "Details did not match back sleeve note."),
    # Pending FIFO claims (in exact submission order)
    ("CF-1002", "Ananya Sharma (Demo)", "CU23CS904", "demo904@campus.example", "Small diagonal scratch beside pairing button.", "Pending", None),
    ("CF-1007", "Karthik Iyer (Demo)", "CU23CS905", "demo905@campus.example", "Faint initials 'KI' written inside slide cover.", "Pending", None),
    ("CF-1014", "Diya Menon (Demo)", "CU23CS906", "demo906@campus.example", "Tiny dent near rim and blue ring seal inside lid.", "Pending", None),
]


def seed_database_if_empty(db_path):
    """Populate SQLite with synthetic records only when the items table is empty."""
    if fetch_item_count(db_path, include_deleted=True) > 0:
        return False

    for idx, rec in enumerate(SYNTHETIC_ITEMS):
        item_id, name, category, desc, loc, dt, rtype, status = rec
        insert_item(
            db_path,
            {
                "item_id": item_id,
                "name": name,
                "category": category,
                "description": desc,
                "location": loc,
                "date": dt,
                "report_type": rtype,
                "status": status,
                "created_at": f"2026-12-{min(21, 1 + (idx // 3)):02d} 09:{idx % 60:02d}:00",
                "updated_at": f"2026-12-{min(21, 1 + (idx // 3)):02d} 09:{idx % 60:02d}:00",
            },
        )

    for rec in SOFT_DELETED_ITEMS:
        item_id, name, category, desc, loc, dt, rtype, prev_status, del_order = rec
        insert_item(
            db_path,
            {
                "item_id": item_id,
                "name": name,
                "category": category,
                "description": desc,
                "location": loc,
                "date": dt,
                "report_type": rtype,
                "status": "Deleted",
                "previous_status": prev_status,
                "is_deleted": 1,
                "deleted_order": del_order,
                "created_at": "2026-12-06 11:00:00",
                "updated_at": "2026-12-20 15:00:00",
            },
        )

    for item_id, cname, cid, contact, proof, target_status, note in SYNTHETIC_CLAIMS:
        claim = insert_claim(
            db_path,
            {
                "item_id": item_id,
                "claimant_name": cname,
                "claimant_id": cid,
                "contact": contact,
                "proof_details": proof,
            },
        )
        if target_status in ("Approved", "Rejected"):
            update_claim_decision(db_path, claim["claim_id"], target_status, note or "")

    log_activity(db_path, "Seed", "Initialized 60 active synthetic records and 2 undoable deletions.", None)
    log_activity(db_path, "Claim", "Loaded 3 pending FIFO claims awaiting reviewer action.", "CF-1002")
    log_activity(db_path, "Report", "Found: Wireless Earbuds Case at Central Library.", "CF-1002")
    log_activity(db_path, "Report", "Found: Wooden Draft T-Square at Design Studio.", "CF-1060")
    return True
