"""F7 – Real Performance Analysis Benchmarks.

Generates deterministic synthetic datasets of sizes 50, 100, and 500 records
and measures REAL execution time using Python's time.perf_counter().
Never fabricates numbers.
"""

import random
import time

from dsa.search_and_hash import HashTable, linear_search_by_name
from dsa.sorting import bubble_sort, insertion_sort


BENCHMARK_SIZES = (50, 100, 500)

_CATEGORIES = (
    "Electronics",
    "Books & Notes",
    "ID & Documents",
    "Accessories",
    "Water Bottles & Bags",
    "Keys",
    "Stationery",
    "Lab Equipment",
)

_ADJECTIVES = (
    "Black", "White", "Silver", "Blue", "Red", "Gray", "Navy", "Green", "Matte", "Compact",
)

_NOUNS = (
    "Bottle", "Notebook", "Charger", "Calculator", "Wallet", "Keychain",
    "Earbuds", "Backpack", "Folder", "Headphones", "Watch", "Flash Drive",
    "Pouch", "Hoodie", "Spectacles", "Umbrella",
)

_LOCATIONS = (
    "Central Library",
    "Engineering Block A – Room 102",
    "Engineering Block B – CS Lab 1",
    "Main Cafeteria",
    "Sports Complex",
    "Auditorium Lobby",
    "Academic Quad",
    "Parking Bay 2",
)


def generate_benchmark_records(size, seed=2026):
    """Build a deterministic shuffled list of `size` synthetic item dicts."""
    rng = random.Random(seed + size)
    records = []
    for i in range(size):
        item_id = f"BM-{1000 + i}"
        name = f"{rng.choice(_ADJECTIVES)} {rng.choice(_NOUNS)} {i:03d}"
        day = 1 + (i % 28)
        month = 1 + ((i // 28) % 12)
        records.append(
            {
                "item_id": item_id,
                "name": name,
                "category": rng.choice(_CATEGORIES),
                "location": rng.choice(_LOCATIONS),
                "date": f"2026-{month:02d}-{day:02d}",
                "report_type": "Lost" if i % 2 == 0 else "Found",
                "status": "Open",
            }
        )
    rng.shuffle(records)
    return records


def _benchmark_linear_search(records, target_name, repeats=15):
    """Measure average Linear Search time over multiple runs."""
    total_ms = 0.0
    comparisons = 0
    for _ in range(repeats):
        _, comps, elapsed_ms = linear_search_by_name(records, target_name)
        total_ms += elapsed_ms
        comparisons = comps
    return total_ms / repeats, comparisons


def _benchmark_hash_lookup(hash_table, target_id, repeats=200):
    """Measure average custom Hash Table lookup time over multiple runs."""
    comparisons = 0
    start = time.perf_counter()
    for _ in range(repeats):
        _, comps = hash_table.search(target_id)
        comparisons = comps
    elapsed_ms = ((time.perf_counter() - start) * 1000.0) / repeats
    return elapsed_ms, comparisons


def run_benchmarks(sizes=BENCHMARK_SIZES):
    """Execute real benchmarks for Linear Search, Hash Table, Bubble Sort, and Insertion Sort."""
    rows = []

    for size in sizes:
        records = generate_benchmark_records(size)
        # Pick the very last element in the shuffled dataset to represent a worst/late search
        target = records[-1]

        # Build custom Hash Table with prime capacity scaled cleanly (~2x size)
        table_cap = max(31, size * 2 + 1)
        ht = HashTable(capacity=table_cap)
        for rec in records:
            ht.insert(rec["item_id"], rec)
        col_stats = ht.collision_stats()

        linear_ms, linear_comps = _benchmark_linear_search(records, target["name"], repeats=15)
        hash_ms, hash_comps = _benchmark_hash_lookup(ht, target["item_id"], repeats=200)

        # Average 3 runs for 50/100 and 1 run for 500 to keep dashboard fast & responsive
        sort_repeats = 3 if size <= 100 else 1
        bubble_total_ms = 0.0
        insertion_total_ms = 0.0
        bubble_comps = 0
        bubble_moves = 0
        insertion_comps = 0
        insertion_moves = 0

        for _ in range(sort_repeats):
            b_res = bubble_sort(records, sort_by="name")
            i_res = insertion_sort(records, sort_by="name")
            bubble_total_ms += b_res["elapsed_ms"]
            insertion_total_ms += i_res["elapsed_ms"]
            bubble_comps = b_res["comparisons"]
            bubble_moves = b_res["moves"]
            insertion_comps = i_res["comparisons"]
            insertion_moves = i_res["moves"]

        rows.append(
            {
                "size": size,
                "linear_search": {
                    "time_ms": round(linear_ms, 5),
                    "comparisons": linear_comps,
                    "time_complexity": "O(n)",
                    "space_complexity": "O(1) aux",
                },
                "hash_table": {
                    "time_ms": round(hash_ms, 6),
                    "comparisons": hash_comps,
                    "capacity": col_stats["capacity"],
                    "collisions": col_stats["collisions"],
                    "load_factor": col_stats["load_factor"],
                    "time_complexity": "O(1) avg / O(n) worst",
                    "space_complexity": "O(n)",
                },
                "bubble_sort": {
                    "time_ms": round(bubble_total_ms / sort_repeats, 4),
                    "comparisons": bubble_comps,
                    "moves": bubble_moves,
                    "time_complexity": "O(n²) avg/worst, O(n) best",
                    "space_complexity": "O(1) aux",
                },
                "insertion_sort": {
                    "time_ms": round(insertion_total_ms / sort_repeats, 4),
                    "comparisons": insertion_comps,
                    "moves": insertion_moves,
                    "time_complexity": "O(n²) avg/worst, O(n) best",
                    "space_complexity": "O(1) aux",
                },
            }
        )

    return {
        "measured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "timer": "Python time.perf_counter()",
        "note": (
            "Measured live on this server using deterministic shuffled synthetic records. "
            "Linear Search averages 15 runs; Hash Table lookup averages 200 runs; "
            "Bubble & Insertion Sort average 3 runs (n=50, 100) and 1 run (n=500)."
        ),
        "rows": rows,
    }


COMPLEXITY_SUMMARY = [
    {
        "module": "F1",
        "name": "Singly Linked List",
        "best": "O(1) insert / O(1) head del",
        "average": "O(n) search / update / del",
        "worst": "O(n)",
        "space": "O(n)",
    },
    {
        "module": "F2",
        "name": "Linear Search",
        "best": "O(1)",
        "average": "O(n)",
        "worst": "O(n)",
        "space": "O(1) aux",
    },
    {
        "module": "F2",
        "name": "Hash Table (Separate Chaining)",
        "best": "O(1)",
        "average": "O(1)",
        "worst": "O(n)",
        "space": "O(n)",
    },
    {
        "module": "F3",
        "name": "Bubble Sort (early exit)",
        "best": "O(n)",
        "average": "O(n²)",
        "worst": "O(n²)",
        "space": "O(1) aux",
    },
    {
        "module": "F3",
        "name": "Insertion Sort",
        "best": "O(n)",
        "average": "O(n²)",
        "worst": "O(n²)",
        "space": "O(1) aux",
    },
    {
        "module": "F4",
        "name": "Category Hash Matcher",
        "best": "O(1) bucket lookup",
        "average": "O(m + m log m) per category",
        "worst": "O(n²)",
        "space": "O(n)",
    },
    {
        "module": "F5",
        "name": "Linked Queue (FIFO)",
        "best": "O(1) enqueue / dequeue",
        "average": "O(1) enqueue / dequeue",
        "worst": "O(1) enqueue / dequeue",
        "space": "O(n)",
    },
    {
        "module": "F6",
        "name": "Linked Stack (LIFO)",
        "best": "O(1) push / pop / peek",
        "average": "O(1) push / pop / peek",
        "worst": "O(1) push / pop / peek",
        "space": "O(n)",
    },
]
