"""Tests for pure EL sorting module (pure_stdlib/sorting.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


# ==============================================================================
# quicksort
# ==============================================================================

def test_quicksort_empty(monkeypatch):
    env = run("import sorting\nr = sorting.quicksort([])", monkeypatch)
    assert env["r"] == []

def test_quicksort_single(monkeypatch):
    env = run("import sorting\nr = sorting.quicksort([42])", monkeypatch)
    assert env["r"] == [42]

def test_quicksort_sorted(monkeypatch):
    env = run("import sorting\nr = sorting.quicksort([1,2,3,4,5])", monkeypatch)
    assert env["r"] == [1,2,3,4,5]

def test_quicksort_reversed(monkeypatch):
    env = run("import sorting\nr = sorting.quicksort([5,4,3,2,1])", monkeypatch)
    assert env["r"] == [1,2,3,4,5]

def test_quicksort_duplicates(monkeypatch):
    env = run("import sorting\nr = sorting.quicksort([3,1,3,2,1,3])", monkeypatch)
    assert env["r"] == [1,1,2,3,3,3]

def test_quicksort_negatives(monkeypatch):
    env = run("import sorting\nr = sorting.quicksort([-3,5,0,-1,2])", monkeypatch)
    assert env["r"] == [-3,-1,0,2,5]


# ==============================================================================
# mergesort
# ==============================================================================

def test_mergesort_empty(monkeypatch):
    env = run("import sorting\nr = sorting.mergesort([])", monkeypatch)
    assert env["r"] == []

def test_mergesort_single(monkeypatch):
    env = run("import sorting\nr = sorting.mergesort([7])", monkeypatch)
    assert env["r"] == [7]

def test_mergesort_even(monkeypatch):
    env = run("import sorting\nr = sorting.mergesort([4,2,6,1])", monkeypatch)
    assert env["r"] == [1,2,4,6]

def test_mergesort_odd(monkeypatch):
    env = run("import sorting\nr = sorting.mergesort([9,3,7,1,5])", monkeypatch)
    assert env["r"] == [1,3,5,7,9]

def test_mergesort_duplicates(monkeypatch):
    env = run("import sorting\nr = sorting.mergesort([2,2,1,1])", monkeypatch)
    assert env["r"] == [1,1,2,2]

def test_mergesort_stability_same_values(monkeypatch):
    """All equal values — order preserved by merge."""
    env = run("import sorting\nr = sorting.mergesort([1,1,1])", monkeypatch)
    assert env["r"] == [1,1,1]


# ==============================================================================
# heapsort
# ==============================================================================

def test_heapsort_empty(monkeypatch):
    env = run("import sorting\nr = sorting.heapsort([])", monkeypatch)
    assert env["r"] == []

def test_heapsort_single(monkeypatch):
    env = run("import sorting\nr = sorting.heapsort([99])", monkeypatch)
    assert env["r"] == [99]

def test_heapsort_unsorted(monkeypatch):
    env = run("import sorting\nr = sorting.heapsort([8,3,5,1,6])", monkeypatch)
    assert env["r"] == [1,3,5,6,8]

def test_heapsort_reversed(monkeypatch):
    env = run("import sorting\nr = sorting.heapsort([5,4,3,2,1])", monkeypatch)
    assert env["r"] == [1,2,3,4,5]

def test_heapsort_duplicates(monkeypatch):
    env = run("import sorting\nr = sorting.heapsort([2,2,1,1,3])", monkeypatch)
    assert env["r"] == [1,1,2,2,3]

def test_heapsort_large(monkeypatch):
    env = run("import sorting\nr = sorting.heapsort([10,9,8,7,6,5,4,3,2,1])", monkeypatch)
    assert env["r"] == [1,2,3,4,5,6,7,8,9,10]


# ==============================================================================
# insertion_sort
# ==============================================================================

def test_insertion_sort_empty(monkeypatch):
    env = run("import sorting\nr = sorting.insertion_sort([])", monkeypatch)
    assert env["r"] == []

def test_insertion_sort_single(monkeypatch):
    env = run("import sorting\nr = sorting.insertion_sort([1])", monkeypatch)
    assert env["r"] == [1]

def test_insertion_sort_reversed(monkeypatch):
    env = run("import sorting\nr = sorting.insertion_sort([5,4,3,2,1])", monkeypatch)
    assert env["r"] == [1,2,3,4,5]

def test_insertion_sort_almost_sorted(monkeypatch):
    env = run("import sorting\nr = sorting.insertion_sort([1,2,3,5,4])", monkeypatch)
    assert env["r"] == [1,2,3,4,5]

def test_insertion_sort_duplicates(monkeypatch):
    env = run("import sorting\nr = sorting.insertion_sort([3,3,1,2,1])", monkeypatch)
    assert env["r"] == [1,1,2,3,3]


# ==============================================================================
# selection_sort
# ==============================================================================

def test_selection_sort_empty(monkeypatch):
    env = run("import sorting\nr = sorting.selection_sort([])", monkeypatch)
    assert env["r"] == []

def test_selection_sort_single(monkeypatch):
    env = run("import sorting\nr = sorting.selection_sort([5])", monkeypatch)
    assert env["r"] == [5]

def test_selection_sort_unsorted(monkeypatch):
    env = run("import sorting\nr = sorting.selection_sort([7,2,9,1,4])", monkeypatch)
    assert env["r"] == [1,2,4,7,9]

def test_selection_sort_duplicates(monkeypatch):
    env = run("import sorting\nr = sorting.selection_sort([2,1,2,1])", monkeypatch)
    assert env["r"] == [1,1,2,2]


# ==============================================================================
# bubble_sort
# ==============================================================================

def test_bubble_sort_empty(monkeypatch):
    env = run("import sorting\nr = sorting.bubble_sort([])", monkeypatch)
    assert env["r"] == []

def test_bubble_sort_single(monkeypatch):
    env = run("import sorting\nr = sorting.bubble_sort([3])", monkeypatch)
    assert env["r"] == [3]

def test_bubble_sort_unsorted(monkeypatch):
    env = run("import sorting\nr = sorting.bubble_sort([6,2,8,1,3])", monkeypatch)
    assert env["r"] == [1,2,3,6,8]

def test_bubble_sort_reversed(monkeypatch):
    env = run("import sorting\nr = sorting.bubble_sort([4,3,2,1])", monkeypatch)
    assert env["r"] == [1,2,3,4]

def test_bubble_sort_duplicates(monkeypatch):
    env = run("import sorting\nr = sorting.bubble_sort([2,2,1,1])", monkeypatch)
    assert env["r"] == [1,1,2,2]

def test_bubble_sort_early_exit(monkeypatch):
    """Already sorted array triggers early exit via swapped=false."""
    env = run("import sorting\nr = sorting.bubble_sort([1,2,3,4])", monkeypatch)
    assert env["r"] == [1,2,3,4]


# ==============================================================================
# is_sorted
# ==============================================================================

def test_is_sorted_ascending(monkeypatch):
    env = run("import sorting\nr = sorting.is_sorted([1,2,3,4,5])", monkeypatch)
    assert env["r"] is True

def test_is_sorted_ascending_false(monkeypatch):
    env = run("import sorting\nr = sorting.is_sorted([1,3,2,4,5])", monkeypatch)
    assert env["r"] is False

def test_is_sorted_empty(monkeypatch):
    env = run("import sorting\nr = sorting.is_sorted([])", monkeypatch)
    assert env["r"] is True

def test_is_sorted_single(monkeypatch):
    env = run("import sorting\nr = sorting.is_sorted([1])", monkeypatch)
    assert env["r"] is True

def test_is_sorted_reverse_true(monkeypatch):
    env = run("import sorting\nr = sorting.is_sorted([5,4,3,2,1], true)", monkeypatch)
    assert env["r"] is True

def test_is_sorted_reverse_false(monkeypatch):
    env = run("import sorting\nr = sorting.is_sorted([5,3,4,2,1], true)", monkeypatch)
    assert env["r"] is False

def test_is_sorted_duplicates_asc(monkeypatch):
    env = run("import sorting\nr = sorting.is_sorted([1,2,2,3])", monkeypatch)
    assert env["r"] is True

def test_is_sorted_duplicates_desc(monkeypatch):
    env = run("import sorting\nr = sorting.is_sorted([3,2,2,1], true)", monkeypatch)
    assert env["r"] is True

def test_is_sorted_equals(monkeypatch):
    """All equal values is considered sorted both ways."""
    env = run("import sorting\nr = sorting.is_sorted([5,5,5])", monkeypatch)
    assert env["r"] is True
    env = run("import sorting\nr = sorting.is_sorted([5,5,5], true)", monkeypatch)
    assert env["r"] is True


# ==============================================================================
# timsort
# ==============================================================================

def test_timsort_empty(monkeypatch):
    env = run("import sorting\nr = sorting.timsort([])", monkeypatch)
    assert env["r"] == []

def test_timsort_single(monkeypatch):
    env = run("import sorting\nr = sorting.timsort([1])", monkeypatch)
    assert env["r"] == [1]

def test_timsort_reversed(monkeypatch):
    env = run("import sorting\nr = sorting.timsort([5,4,3,2,1])", monkeypatch)
    assert env["r"] == [1,2,3,4,5]

def test_timsort_unsorted(monkeypatch):
    env = run("import sorting\nr = sorting.timsort([9,2,7,1,5])", monkeypatch)
    assert env["r"] == [1,2,5,7,9]

def test_timsort_duplicates(monkeypatch):
    env = run("import sorting\nr = sorting.timsort([2,2,1,1,3])", monkeypatch)
    assert env["r"] == [1,1,2,2,3]

def test_timsort_large(monkeypatch):
    """128 elements — exercises merge phases after insertion-sort runs."""
    import random
    raw = list(range(128, 0, -1))
    code = "import sorting\nr = sorting.timsort(" + str(raw) + ")"
    env = run(code, monkeypatch)
    assert env["r"] == list(range(1, 129))


# ==============================================================================
# counting_sort
# ==============================================================================

def test_counting_sort_empty(monkeypatch):
    env = run("import sorting\nr = sorting.counting_sort([])", monkeypatch)
    assert env["r"] == []

def test_counting_sort_small(monkeypatch):
    env = run("import sorting\nr = sorting.counting_sort([4,2,3,1])", monkeypatch)
    assert env["r"] == [1,2,3,4]

def test_counting_sort_duplicates(monkeypatch):
    env = run("import sorting\nr = sorting.counting_sort([3,1,3,2,1])", monkeypatch)
    assert env["r"] == [1,1,2,3,3]

def test_counting_sort_with_maxval(monkeypatch):
    env = run("import sorting\nr = sorting.counting_sort([3,1,2], 5)", monkeypatch)
    assert env["r"] == [1,2,3]

def test_counting_sort_negatives(monkeypatch):
    env = run("import sorting\nr = sorting.counting_sort([-2,3,0,-1])", monkeypatch)
    assert env["r"] == [-2,-1,0,3]

def test_counting_sort_range(monkeypatch):
    """Consecutive values in reverse."""
    env = run("import sorting\nr = sorting.counting_sort([10,9,8,7])", monkeypatch)
    assert env["r"] == [7,8,9,10]

def test_counting_sort_zero_based(monkeypatch):
    env = run("import sorting\nr = sorting.counting_sort([0,0,1,0])", monkeypatch)
    assert env["r"] == [0,0,0,1]


# ==============================================================================
# radix_sort
# ==============================================================================

def test_radix_sort_empty(monkeypatch):
    env = run("import sorting\nr = sorting.radix_sort([])", monkeypatch)
    assert env["r"] == []

def test_radix_sort_single(monkeypatch):
    env = run("import sorting\nr = sorting.radix_sort([100])", monkeypatch)
    assert env["r"] == [100]

def test_radix_sort_multi_digit(monkeypatch):
    env = run("import sorting\nr = sorting.radix_sort([100,20,3,500,1])", monkeypatch)
    assert env["r"] == [1,3,20,100,500]

def test_radix_sort_same_radix(monkeypatch):
    env = run("import sorting\nr = sorting.radix_sort([333,111,222])", monkeypatch)
    assert env["r"] == [111,222,333]

def test_radix_sort_varied(monkeypatch):
    env = run("import sorting\nr = sorting.radix_sort([9,99,999,1,10,100])", monkeypatch)
    assert env["r"] == [1,9,10,99,100,999]

def test_radix_sort_large_gap(monkeypatch):
    env = run("import sorting\nr = sorting.radix_sort([1,10000,500,100000])", monkeypatch)
    assert env["r"] == [1,500,10000,100000]

def test_radix_sort_duplicates(monkeypatch):
    env = run("import sorting\nr = sorting.radix_sort([50,20,50,10,20])", monkeypatch)
    assert env["r"] == [10,20,20,50,50]

def test_radix_sort_already_sorted(monkeypatch):
    env = run("import sorting\nr = sorting.radix_sort([1,2,3,4,5])", monkeypatch)
    assert env["r"] == [1,2,3,4,5]


# ==============================================================================
# Cross-algorithm consistency — all must agree on same results
# ==============================================================================

def test_all_sort_agree_on_mixed(monkeypatch):
    code = """import sorting
data = [5,3,8,1,9,2,7,4,6,0]
r1 = sorting.quicksort(data[:])
r2 = sorting.mergesort(data[:])
r3 = sorting.heapsort(data[:])
r4 = sorting.insertion_sort(data[:])
r5 = sorting.selection_sort(data[:])
r6 = sorting.bubble_sort(data[:])
r7 = sorting.timsort(data[:])
r8 = sorting.counting_sort(data[:])
r9 = sorting.radix_sort(data[:])
expected = [0,1,2,3,4,5,6,7,8,9]
all_match = r1 == expected and r2 == expected and r3 == expected
all_match = all_match and r4 == expected and r5 == expected and r6 == expected
all_match = all_match and r7 == expected and r8 == expected and r9 == expected
"""
    env = run(code, monkeypatch)
    assert env["all_match"] is True

def test_all_sort_agree_on_duplicates(monkeypatch):
    code = """import sorting
data = [4,2,4,1,3,2,1,3]
r1 = sorting.quicksort(data[:])
r2 = sorting.mergesort(data[:])
r3 = sorting.heapsort(data[:])
r4 = sorting.insertion_sort(data[:])
r5 = sorting.selection_sort(data[:])
r6 = sorting.bubble_sort(data[:])
r7 = sorting.timsort(data[:])
r8 = sorting.counting_sort(data[:])
r9 = sorting.radix_sort(data[:])
expected = [1,1,2,2,3,3,4,4]
all_match = r1 == expected and r2 == expected and r3 == expected
all_match = all_match and r4 == expected and r5 == expected and r6 == expected
all_match = all_match and r7 == expected and r8 == expected and r9 == expected
"""
    env = run(code, monkeypatch)
    assert env["all_match"] is True


# ==============================================================================
# Edge: empty across all
# ==============================================================================

def test_all_sort_empty(monkeypatch):
    code = """import sorting
r1 = sorting.quicksort([])
r2 = sorting.mergesort([])
r3 = sorting.heapsort([])
r4 = sorting.insertion_sort([])
r5 = sorting.selection_sort([])
r6 = sorting.bubble_sort([])
r7 = sorting.timsort([])
r8 = sorting.counting_sort([])
r9 = sorting.radix_sort([])
all_empty = r1 == [] and r2 == [] and r3 == []
all_empty = all_empty and r4 == [] and r5 == [] and r6 == []
all_empty = all_empty and r7 == [] and r8 == [] and r9 == []
"""
    env = run(code, monkeypatch)
    assert env["all_empty"] is True


# ==============================================================================
# Edge: single element across all
# ==============================================================================

def test_all_sort_single(monkeypatch):
    code = """import sorting
r1 = sorting.quicksort([42])
r2 = sorting.mergesort([42])
r3 = sorting.heapsort([42])
r4 = sorting.insertion_sort([42])
r5 = sorting.selection_sort([42])
r6 = sorting.bubble_sort([42])
r7 = sorting.timsort([42])
r8 = sorting.counting_sort([42])
r9 = sorting.radix_sort([42])
all_same = r1 == [42] and r2 == [42] and r3 == [42]
all_same = all_same and r4 == [42] and r5 == [42] and r6 == [42]
all_same = all_same and r7 == [42] and r8 == [42] and r9 == [42]
"""
    env = run(code, monkeypatch)
    assert env["all_same"] is True
