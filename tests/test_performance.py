from dsa.performance import run_benchmarks


def test_benchmarks_cover_50_100_500():
    result = run_benchmarks(sizes=(50, 100, 500))
    assert "perf_counter" in result["timer"]
    sizes = [row["size"] for row in result["rows"]]
    assert sizes == [50, 100, 500]
    for row in result["rows"]:
        assert row["linear_search"]["time_ms"] >= 0
        assert row["linear_search"]["comparisons"] == row["size"]
        assert row["hash_table"]["time_ms"] >= 0
        assert row["hash_table"]["comparisons"] >= 1
        assert row["bubble_sort"]["time_ms"] >= 0
        assert row["bubble_sort"]["comparisons"] > 0
        assert row["insertion_sort"]["time_ms"] >= 0
        assert row["insertion_sort"]["comparisons"] > 0
