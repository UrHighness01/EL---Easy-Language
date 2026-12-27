import sorting

def test_quicksort():
    arr = [3, 6, 8, 10, 1, 2, 1]
    result = sorting.quicksort(arr)
    assert result == [1, 1, 2, 3, 6, 8, 10]

    arr = [5, 2, 9, 1, 5, 6]
    result = sorting.quicksort(arr)
    assert result == [1, 2, 5, 5, 6, 9]

    print("✓ test_quicksort")

def test_mergesort():
    arr = [3, 6, 8, 10, 1, 2, 1]
    result = sorting.mergesort(arr)
    assert result == [1, 1, 2, 3, 6, 8, 10]

    arr = [5, 2, 9, 1, 5, 6]
    result = sorting.mergesort(arr)
    assert result == [1, 2, 5, 5, 6, 9]

    print("✓ test_mergesort")

def test_heapsort():
    arr = [3, 6, 8, 10, 1, 2, 1]
    result = sorting.heapsort(arr)
    assert result == [1, 1, 2, 3, 6, 8, 10]

    print("✓ test_heapsort")

def test_insertion_sort():
    arr = [3, 6, 8, 10, 1, 2, 1]
    result = sorting.insertion_sort(arr)
    assert result == [1, 1, 2, 3, 6, 8, 10]

    print("✓ test_insertion_sort")

def test_selection_sort():
    arr = [3, 6, 8, 10, 1, 2, 1]
    result = sorting.selection_sort(arr)
    assert result == [1, 1, 2, 3, 6, 8, 10]

    print("✓ test_selection_sort")

def test_bubble_sort():
    arr = [3, 6, 8, 10, 1, 2, 1]
    result = sorting.bubble_sort(arr)
    assert result == [1, 1, 2, 3, 6, 8, 10]

    print("✓ test_bubble_sort")

def test_is_sorted():
    assert sorting.is_sorted([1, 2, 3, 4, 5])
    assert sorting.is_sorted([1, 1, 2, 3])
    assert not sorting.is_sorted([1, 3, 2, 4])
    assert sorting.is_sorted([5, 4, 3, 2, 1], reverse=true)
    assert not sorting.is_sorted([5, 4, 3, 2, 1], reverse=false)

    print("✓ test_is_sorted")

def test_timsort():
    arr = [3, 6, 8, 10, 1, 2, 1]
    result = sorting.timsort(arr)
    assert result == [1, 1, 2, 3, 6, 8, 10]

    print("✓ test_timsort")

def test_counting_sort():
    arr = [3, 6, 8, 10, 1, 2, 1]
    result = sorting.counting_sort(arr)
    assert result == [1, 1, 2, 3, 6, 8, 10]

    print("✓ test_counting_sort")

def test_radix_sort():
    arr = [170, 45, 75, 90, 802, 24, 2, 66]
    result = sorting.radix_sort(arr)
    assert result == [2, 24, 45, 66, 75, 90, 170, 802]

    print("✓ test_radix_sort")

def test_radix_sort_negative_numbers():
    arr = [5, -3, 10, -8, 0, 100, -100]
    result = sorting.radix_sort(arr)
    assert result == [-100, -8, -3, 0, 5, 10, 100]

    arr2 = [-5, -5, -5]
    result2 = sorting.radix_sort(arr2)
    assert result2 == [-5, -5, -5]

    arr3 = [-1, -2, -3]
    result3 = sorting.radix_sort(arr3)
    assert result3 == [-3, -2, -1]

    print("✓ test_radix_sort_negative_numbers")

def test_empty_arrays():
    assert sorting.quicksort([]) == []
    assert sorting.mergesort([]) == []
    assert sorting.insertion_sort([]) == []

    print("✓ test_empty_arrays")

def test_single_element():
    assert sorting.quicksort([5]) == [5]
    assert sorting.mergesort([5]) == [5]
    assert sorting.heapsort([5]) == [5]

    print("✓ test_single_element")

def run_all():
    test_quicksort()
    test_mergesort()
    test_heapsort()
    test_insertion_sort()
    test_selection_sort()
    test_bubble_sort()
    test_is_sorted()
    test_timsort()
    test_counting_sort()
    test_radix_sort()
    test_radix_sort_negative_numbers()
    test_empty_arrays()
    test_single_element()
    print("\n✅ All sorting tests passed!")

run_all()
