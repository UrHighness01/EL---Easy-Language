import functools

def add(x, y):
    return x + y

def multiply(x, y):
    return x * y

def square(x):
    return x * x

def increment(x):
    return x + 1

def is_positive(x):
    return x > 0

def test_reduce_list():
    result = functools.reduce_list(add, [1, 2, 3, 4], 0)
    assert result == 10

    result = functools.reduce_list(multiply, [1, 2, 3, 4], 1)
    assert result == 24

    print("✓ test_reduce_list")

def test_filter_list():
    result = functools.filter_list(is_positive, [-2, -1, 0, 1, 2, 3])
    assert result == [1, 2, 3]

    print("✓ test_filter_list")

def test_map_list():
    result = functools.map_list(square, [1, 2, 3, 4])
    assert result == [1, 4, 9, 16]

    result = functools.map_list(increment, [1, 2, 3])
    assert result == [2, 3, 4]

    print("✓ test_map_list")

def test_compose():
    inc_then_square = functools.compose(square, increment)
    result = inc_then_square(3)
    assert result == 16

    print("✓ test_compose")

def test_identity():
    assert functools.identity(5) == 5
    assert functools.identity("hello") == "hello"

    print("✓ test_identity")

def test_constant():
    always_42 = functools.constant(42)
    assert always_42(1) == 42
    assert always_42("anything") == 42

    print("✓ test_constant")

def subtract(x, y):
    return x - y

def test_flip():
    flipped_subtract = functools.flip(subtract)
    assert subtract(10, 3) == 7
    assert flipped_subtract(10, 3) == -7

    print("✓ test_flip")

def test_apply():
    result = functools.apply(add, [3, 5])
    assert result == 8

    print("✓ test_apply")

def run_all():
    test_reduce_list()
    test_filter_list()
    test_map_list()
    test_compose()
    test_identity()
    test_constant()
    test_flip()
    test_apply()
    print("\n✅ All functools tests passed!")

run_all()
