# CampusFind – Campus Lost and Found Management System

**Chanakya University, School of Engineering**  
**Student:** S Dheeraj Srinivas | **Reg. No.:** 24UG00385  
**Course:** Data Structures and Algorithms – V Semester, B.Tech, 2026–27  
**Submission Date:** 29 December 2026 (Individual Mini-Project)

CampusFind is a beginner-friendly, full-stack web application built with **Python (Flask)**, **HTML/CSS/JavaScript**, **SQLite**, and **seven manually implemented Data Structures and Algorithms (F1–F7)** from scratch—without replacing the assessed DSA logic with Python's built-in `sort()`, `sorted()`, `dict`-as-hash-table, `collections.deque`, or external DSA libraries.

---

## Features & Application Pages

1. **Dashboard (`/`)** – Summary statistics (Total Lost, Total Found, Pending Claims, Returned Items), recent activity feed, quick actions, and DSA module overview.
2. **Report Lost Item (`/report/lost`)** – Log a lost item and automatically check the category-indexed Hash Table for potential Found matches.
3. **Report Found Item (`/report/found`)** – Log a found item and index it in the custom category Hash Table.
4. **All Items (`/items`)** – View active records traversed from the Singly Linked List, filter by type/status/category, sort manually via **Bubble Sort** or **Insertion Sort**, compare both side-by-side, edit records, or delete them onto the Undo Stack.
5. **Search Items (`/search`)** – Run **Linear Search** (by name or category) or **Hash Table Lookup** (exact Item ID or normalized item name), with live comparison counts, timing, collision diagnostics, and safe missing-key handling.
6. **Match Suggestions (`/matches`)** – View category-indexed Lost ↔ Found candidates scored by category, similar name, location, and date proximity, complete with clear explanations. *A suggested match never proves ownership automatically.*
7. **Manage Claims (`/claims`)** – Submit claim requests, inspect the **FIFO linked Queue**, and approve or reject only the front claim. Items are marked **Returned** *only after* approval.
8. **Undo Deleted Items (`/undo`)** – Inspect the **LIFO linked Stack**, peek at the top deleted record, and restore the most recently deleted item across SQLite, the Linked List, Hash Tables, and Category Index.
9. **Performance Analysis (`/performance`)** – Live `time.perf_counter()` benchmarks for `n = 50`, `100`, and `500` records comparing Linear Search, Hash Table Lookup, Bubble Sort, and Insertion Sort with interactive inline SVG graphs (works offline too!) and complexity tables.
10. **About Project (`/about`)** – Objectives, architecture, tech stack, live in-memory DSA health metrics, and beginner-friendly explanations.

---

## Seven Compulsory DSA Modules (Implemented From Scratch)

| Module | File | Data Structure / Algorithm | Purpose | Time Complexity | Space |
|---|---|---|---|---|---|
| **F1** | `dsa/linked_list.py` | `Node`, `SinglyLinkedList` | Dynamic storage of active lost & found items | Insert `O(1)` (tail), Search/Update/Delete/Traverse `O(n)` | `O(n)` |
| **F2** | `dsa/search_and_hash.py` | Linear Search & `HashTable` / `MultiValueHashTable` (separate chaining) | Name/category search + exact ID & normalized name lookup | Linear `O(n)`, Hash `O(1)` avg / `O(n)` worst | `O(n)` |
| **F3** | `dsa/sorting.py` | Manual Bubble Sort (early exit) & Insertion Sort | Sort by name/date and compare comparisons & moves | Best `O(n)`, Avg/Worst `O(n²)` | `O(1)` aux |
| **F4** | `dsa/matcher.py` | Category-indexed `MultiValueHashTable` + rule scoring | Suggest potential Found matches with reasons | `O(1)` bucket lookup + `O(m²)` small sort | `O(n)` |
| **F5** | `dsa/claim_queue.py` | Linked `ClaimQueue` (FIFO) | First-come claim review before marking Returned | Enqueue / Dequeue / Peek `O(1)` | `O(n)` |
| **F6** | `dsa/undo_stack.py` | Linked `UndoStack` (LIFO) | Restore most recently deleted items | Push / Pop / Peek `O(1)` | `O(n)` |
| **F7** | `dsa/performance.py` | `time.perf_counter()` benchmark runner | Measure real runtimes for `n = 50, 100, 500` | — | — |

---

## Project Structure

```text
Campusfind/
├── app.py                        # Flask routes (all 10 pages + /api/benchmarks)
├── config.py                     # Environment-driven configuration
├── requirements.txt              # Python dependencies
├── render.yaml                   # Render deployment configuration
├── dsa/                          # All 7 manual DSA modules (F1–F7)
├── database/                     # SQLite schema, CRUD helpers & 60+ synthetic records
├── services/campusfind_service.py # Thread-safe SQLite <-> DSA synchronization
├── templates/                    # Jinja2 HTML templates (University ERP theme)
├── static/                       # Responsive CSS & lightweight JS
├── tests/                        # Automated pytest suite (17 unit & integration tests)
├── scripts/generate_report.py    # Generates PDF Technical Report from real data
└── submission/                   # Report PDF, screenshots, test & benchmark logs
```

---

## Local Setup & Execution

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/CampusFind.git
cd CampusFind
```

### 2. Create and activate a virtual environment
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
python app.py
```
Open **http://127.0.0.1:5000** in your browser.  
On first launch, CampusFind automatically creates `campusfind.db` and seeds **60 active synthetic records**, **2 soft-deleted items** (for LIFO Undo), and **3 pending claims** (for FIFO review). No real student personal data is included.

### 5. Run automated tests
```bash
pytest -v
```

### 6. Regenerate the PDF Technical Report
```bash
python scripts/generate_report.py
```

---

## Deployment on Render

This repository includes a ready-to-use `render.yaml` blueprint:
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn "app:create_app()" --bind 0.0.0.0:$PORT --workers 1 --threads 4`
- **Environment Variables:** `SECRET_KEY` (auto-generated), `REVIEWER_PASSCODE` (set privately in Render dashboard to unlock private claim verification — never commit it to Git!), `AUTO_SEED=true`, `DATABASE_PATH=/tmp/campusfind.db`

To test private reviewer verification locally:
```powershell
$env:REVIEWER_PASSCODE = "your-local-demo-passcode"
.\.venv\Scripts\python.exe app.py
```

> **Persistence Note:** On Render's free tier, `/tmp` is ephemeral across restarts/redeploys; the app cleanly re-initializes and seeds on startup so the live demo always works. Attach a paid Render Persistent Disk and point `DATABASE_PATH` to the mount path (e.g., `/var/data/campusfind.db`) for durable production storage.

---

## Visual Theme Note

Because `https://students.chanakyauniversity.edu.in/` could not be inspected in the development environment, CampusFind uses a clean, restrained **University ERP-style institutional theme** instead of claiming exact official brand colours. All theme tokens are centralized in `static/css/style.css` (`:root`) for easy customization.

---

## Project Deliverables

- **GitHub Repository:** https://github.com/Dheeraj77-55/CampusFind
- **Technical Report PDF:** `submission/CampusFind_Technical_Report.pdf`
- **Screenshots:** `submission/screenshots/`
- **Automated Test Results:** `submission/test_results.txt`
- **Performance Benchmark Data:** `submission/benchmark_results.json`
- **Live Demo URL:** *(update here once deployed on Render)*
