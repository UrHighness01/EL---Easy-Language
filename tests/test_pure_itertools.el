# Test itertools module (collection utilities)
import pure_itertools

def test_chain():
    result = pure_itertools.chain([[1, 2], [3, 4], [5]])
    assert result == [1, 2, 3, 4, 5]

    print("✓ test_chain")

def test_product():
    result = pure_itertools.product([1, 2], ["a", "b"])
    assert len(result) == 4
    assert result[0]["first"] == 1
    assert result[0]["second"] == "a"

    print("✓ test_product")

def test_permutations():
    result = pure_itertools.permutations([1, 2, 3], 2)
    assert len(result) == 6

    print("✓ test_permutations")

def test_combinations():
    result = pure_itertools.combinations([1, 2, 3, 4], 2)
    assert len(result) == 6

    result = pure_itertools.combinations([1, 2, 3], 3)
    assert result == [[1, 2, 3]]

    print("✓ test_combinations")

def test_combinations_with_replacement():
    result = pure_itertools.combinations_with_replacement([1, 2], 2)
    assert len(result) == 3

    print("✓ test_combinations_with_replacement")

def get_first_char(s):
    return s[0]

def test_groupby():
    data = ["apple", "apricot", "banana", "berry", "cherry"]
    result = pure_itertools.groupby(data, get_first_char)

    assert len(result) == 3
    assert result[0]["key"] == "a"
    assert len(result[0]["values"]) == 2

    print("✓ test_groupby")

def test_islice():
    result = pure_itertools.islice([1, 2, 3, 4, 5], 2, 4)
    assert result == [3, 4]

    result = pure_itertools.islice([1, 2, 3, 4, 5], 3)
    assert result == [1, 2, 3]

    print("✓ test_islice")

def test_zip_lists():
    result = pure_itertools.zip_lists([1, 2, 3], ["a", "b", "c"])
    assert len(result) == 3
    assert result[0]["first"] == 1
    assert result[0]["second"] == "a"

    print("✓ test_zip_lists")

def test_flatten():
    result = pure_itertools.flatten([[1, 2], [3, 4], [5]])
    assert result == [1, 2, 3, 4, 5]

    print("✓ test_flatten")

def test_deep_flatten():
    result = pure_itertools.deep_flatten([[1, [2, 3]], [4, [5, [6]]]])
    assert result == [1, 2, 3, 4, 5, 6]

    print("✓ test_deep_flatten")

def test_take():
    result = pure_itertools.take([1, 2, 3, 4, 5], 3)
    assert result == [1, 2, 3]

    print("✓ test_take")

def test_drop():
    result = pure_itertools.drop([1, 2, 3, 4, 5], 2)
    assert result == [3, 4, 5]

    print("✓ test_drop")

def is_even(n):
    return n % 2 == 0

def test_partition():
    result = pure_itertools.partition(is_even, [1, 2, 3, 4, 5, 6])
    assert result["true"] == [2, 4, 6]
    assert result["false"] == [1, 3, 5]

    print("✓ test_partition")

def test_unique():
    result = pure_itertools.unique([1, 2, 2, 3, 1, 4, 3])
    assert result == [1, 2, 3, 4]

    print("✓ test_unique")

def run_all():
    test_chain()
    test_product()
    test_permutations()
    test_combinations()
    test_combinations_with_replacement()
    test_groupby()
    test_islice()
    test_zip_lists()
    test_flatten()
    test_deep_flatten()
    test_take()
    test_drop()
    test_partition()
    test_unique()
    print("\n✅ All collections tests passed!")

run_all()
