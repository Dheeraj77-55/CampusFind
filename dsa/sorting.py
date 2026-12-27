"""F3 – Manual Bubble Sort and Insertion Sort Algorithms.

Both algorithms are implemented completely from scratch without calling
Python's built-in sort() or sorted(). They return exact comparison counts,
swap/shift counts, and wall-clock execution time measured via perf_counter().
"""

import time


def _copy_list(items):
    """Create a shallow copy using a manual loop so original input stays untouched."""
    copied = []
    for item in items:
        copied.append(item)
    return copied


def _sort_key_value(item, sort_by):
    """Extract a comparable value for sorting by 'name', 'date', 'score', or 'id'."""
    if sort_by == "date":
        return str(item.get("date", ""))
    if sort_by == "score":
        return item.get("score", 0)
    if sort_by == "id":
        return str(item.get("item_id", ""))
    # Default: item name (case-insensitive)
    return str(item.get("name", "")).strip().lower()


def _should_come_before(val_a, val_b, reverse=False):
    if reverse:
        return val_a > val_b
    return val_a < val_b


def bubble_sort(items, sort_by="name", reverse=False):
    """Sort items manually using Bubble Sort with early-exit optimization.

    Returns a dictionary containing sorted items and runtime metrics.
    Time Complexity: Best O(n), Average O(n^2), Worst O(n^2).
    Space Complexity: O(n) for the output copy (O(1) auxiliary in-place).
    """
    arr = _copy_list(items)
    n = len(arr)
    comparisons = 0
    swaps = 0

    start = time.perf_counter()
    for i in range(n - 1):
        swapped = False
        for j in range(n - 1 - i):
            comparisons += 1
            left_val = _sort_key_value(arr[j], sort_by)
            right_val = _sort_key_value(arr[j + 1], sort_by)
            if _should_come_before(right_val, left_val, reverse=reverse):
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swaps += 1
                swapped = True
        # Early exit if the array is already sorted
        if not swapped:
            break
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    return {
        "algorithm": "Bubble Sort",
        "items": arr,
        "comparisons": comparisons,
        "moves": swaps,
        "elapsed_ms": elapsed_ms,
        "input_size": n,
    }


def insertion_sort(items, sort_by="name", reverse=False):
    """Sort items manually using Insertion Sort.

    Returns a dictionary containing sorted items and runtime metrics.
    Time Complexity: Best O(n), Average O(n^2), Worst O(n^2).
    Space Complexity: O(n) for the output copy (O(1) auxiliary in-place).
    """
    arr = _copy_list(items)
    n = len(arr)
    comparisons = 0
    shifts = 0

    start = time.perf_counter()
    for i in range(1, n):
        current_item = arr[i]
        current_val = _sort_key_value(current_item, sort_by)
        j = i - 1

        while j >= 0:
            comparisons += 1
            prev_val = _sort_key_value(arr[j], sort_by)
            if _should_come_before(current_val, prev_val, reverse=reverse):
                arr[j + 1] = arr[j]
                shifts += 1
                j -= 1
            else:
                break
        arr[j + 1] = current_item
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    return {
        "algorithm": "Insertion Sort",
        "items": arr,
        "comparisons": comparisons,
        "moves": shifts,
        "elapsed_ms": elapsed_ms,
        "input_size": n,
    }


def compare_sorts(items, sort_by="name", reverse=False):
    """Run both Bubble Sort and Insertion Sort on identical copies of items."""
    bubble_result = bubble_sort(items, sort_by=sort_by, reverse=reverse)
    insertion_result = insertion_sort(items, sort_by=sort_by, reverse=reverse)
    return {
        "sort_by": sort_by,
        "reverse": reverse,
        "input_size": len(items),
        "bubble": bubble_result,
        "insertion": insertion_result,
    }
