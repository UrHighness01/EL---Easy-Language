import searching

def test_binary_search():
    arr = [1, 3, 5, 7, 9, 11, 13, 15]

    assert searching.binary_search(arr, 7) == 3
    assert searching.binary_search(arr, 1) == 0
    assert searching.binary_search(arr, 15) == 7
    assert searching.binary_search(arr, 6) == -1
    assert searching.binary_search(arr, 20) == -1

    print("✓ test_binary_search")

def test_linear_search():
    arr = [5, 2, 8, 1, 9, 3, 7]

    assert searching.linear_search(arr, 8) == 2
    assert searching.linear_search(arr, 5) == 0
    assert searching.linear_search(arr, 7) == 6
    assert searching.linear_search(arr, 10) == -1

    print("✓ test_linear_search")

def test_interpolation_search():
    arr = [1, 3, 5, 7, 9, 11, 13, 15]

    assert searching.interpolation_search(arr, 7) == 3
    assert searching.interpolation_search(arr, 1) == 0
    assert searching.interpolation_search(arr, 15) == 7
    assert searching.interpolation_search(arr, 6) == -1

    print("✓ test_interpolation_search")

def test_exponential_search():
    arr = [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25]

    assert searching.exponential_search(arr, 7) == 3
    assert searching.exponential_search(arr, 1) == 0
    assert searching.exponential_search(arr, 25) == 12
    assert searching.exponential_search(arr, 6) == -1

    print("✓ test_exponential_search")

def test_jump_search():
    arr = [1, 3, 5, 7, 9, 11, 13, 15]

    result = searching.jump_search(arr, 7)
    assert result == 3

    result = searching.jump_search(arr, 1)
    assert result == 0

    result = searching.jump_search(arr, 6)
    assert result == -1

    print("✓ test_jump_search")

def test_ternary_search():
    arr = [1, 3, 5, 7, 9, 11, 13, 15]

    assert searching.ternary_search(arr, 7) == 3
    assert searching.ternary_search(arr, 1) == 0
    assert searching.ternary_search(arr, 15) == 7
    assert searching.ternary_search(arr, 6) == -1

    print("✓ test_ternary_search")

def test_find_first_occurrence():
    arr = [1, 2, 2, 2, 3, 4, 5, 5, 5, 6]

    assert searching.find_first_occurrence(arr, 2) == 1
    assert searching.find_first_occurrence(arr, 5) == 6
    assert searching.find_first_occurrence(arr, 1) == 0
    assert searching.find_first_occurrence(arr, 7) == -1

    print("✓ test_find_first_occurrence")

def test_find_last_occurrence():
    arr = [1, 2, 2, 2, 3, 4, 5, 5, 5, 6]

    assert searching.find_last_occurrence(arr, 2) == 3
    assert searching.find_last_occurrence(arr, 5) == 8
    assert searching.find_last_occurrence(arr, 6) == 9
    assert searching.find_last_occurrence(arr, 7) == -1

    print("✓ test_find_last_occurrence")

def test_empty_array():
    assert searching.binary_search([], 5) == -1
    assert searching.linear_search([], 5) == -1
    assert searching.exponential_search([], 5) == -1

    print("✓ test_empty_array")

def test_single_element():
    assert searching.binary_search([5], 5) == 0
    assert searching.binary_search([5], 3) == -1
    assert searching.linear_search([5], 5) == 0

    print("✓ test_single_element")

def run_all():
    test_binary_search()
    test_linear_search()
    test_interpolation_search()
    test_exponential_search()
    test_jump_search()
    test_ternary_search()
    test_find_first_occurrence()
    test_find_last_occurrence()
    test_empty_array()
    test_single_element()
    print("\n✅ All searching tests passed!")

run_all()
