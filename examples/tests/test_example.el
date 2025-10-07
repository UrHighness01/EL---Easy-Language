# Example test file for EL Testing Framework
# Demonstrates various test patterns

def test_arithmetic_addition():
    assert 2 + 2 == 4

def test_arithmetic_subtraction():
    result = 10 - 3
    assert result == 7

def test_arithmetic_multiplication():
    assert 3 * 4 == 12

def test_arithmetic_division():
    result = 20 / 4
    assert result == 5.0

def test_string_concatenation():
    s1 = "Hello, "
    s2 = "World!"
    result = s1 + s2
    assert result == "Hello, World!"

def test_list_operations():
    lst = [1, 2, 3]
    lst.append(4)
    assert len(lst) == 4
    assert lst[3] == 4

def test_dict_operations():
    d = {"a": 1, "b": 2, "c": 3}
    assert len(d) == 3
    assert d["c"] == 3

def test_conditional_logic():
    x = 10
    if x > 5:
        result = "big"
    else:
        result = "small"
    assert result == "big"

def test_loop_accumulation():
    total = 0
    for i in range(5):
        total = total + i
    assert total == 10

def test_function_call():
    def add(a, b):
        return a + b

    result = add(3, 4)
    assert result == 7

def test_exception_handling():
    x = 10  # Test that we can use try/except (basic syntax check)
    try:
        result = x / 2
    except ZeroDivisionError:
        result = 0

    assert result == 5
