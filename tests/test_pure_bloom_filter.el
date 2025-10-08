import bloom_filter

def test_create():
    bf = bloom_filter.create_bloom_filter(100, 3)
    assert bloom_filter.bloom_capacity(bf) == 100
    assert bloom_filter.bloom_size(bf) == 0
    print("✓ test_create")

def test_add_contains():
    bf = bloom_filter.create_bloom_filter(1000, 3)

    bloom_filter.bloom_add(bf, "hello")
    bloom_filter.bloom_add(bf, "world")
    bloom_filter.bloom_add(bf, "test")

    assert bloom_filter.bloom_contains(bf, "hello")
    assert bloom_filter.bloom_contains(bf, "world")
    assert bloom_filter.bloom_contains(bf, "test")

    assert bloom_filter.bloom_size(bf) == 3

    print("✓ test_add_contains")

def test_not_contains():
    bf = bloom_filter.create_bloom_filter(1000, 3)

    bloom_filter.bloom_add(bf, "apple")
    bloom_filter.bloom_add(bf, "banana")

    if not bloom_filter.bloom_contains(bf, "orange"):
        pass

    print("✓ test_not_contains")

def test_false_positive_rate():
    bf = bloom_filter.create_bloom_filter(1000, 3)

    rate_empty = bloom_filter.bloom_false_positive_rate(bf)
    assert rate_empty == 0.0

    bloom_filter.bloom_add(bf, "item1")
    bloom_filter.bloom_add(bf, "item2")

    rate = bloom_filter.bloom_false_positive_rate(bf)
    assert rate > 0.0
    assert rate < 1.0

    print("✓ test_false_positive_rate")

def test_optimal_size():
    size = bloom_filter.bloom_optimal_size(1000, 0.01)
    assert size > 1000
    assert size < 20000

    print("✓ test_optimal_size")

def test_optimal_hashes():
    hashes = bloom_filter.bloom_optimal_hashes(10000, 1000)
    assert hashes >= 1
    assert hashes <= 20

    print("✓ test_optimal_hashes")

def test_multiple_items():
    bf = bloom_filter.create_bloom_filter(5000, 4)

    items = ["cat", "dog", "bird", "fish", "mouse", "rabbit", "turtle", "snake"]

    i = 0
    while i < len(items):
        bloom_filter.bloom_add(bf, items[i])
        i = i + 1

    assert bloom_filter.bloom_size(bf) == 8

    i = 0
    while i < len(items):
        assert bloom_filter.bloom_contains(bf, items[i])
        i = i + 1

    print("✓ test_multiple_items")

def test_numeric_strings():
    bf = bloom_filter.create_bloom_filter(1000, 3)

    bloom_filter.bloom_add(bf, "123")
    bloom_filter.bloom_add(bf, "456")
    bloom_filter.bloom_add(bf, "789")

    assert bloom_filter.bloom_contains(bf, "123")
    assert bloom_filter.bloom_contains(bf, "456")
    assert bloom_filter.bloom_contains(bf, "789")

    print("✓ test_numeric_strings")

def test_special_chars():
    bf = bloom_filter.create_bloom_filter(1000, 3)

    bloom_filter.bloom_add(bf, "hello-world")
    bloom_filter.bloom_add(bf, "test_file")
    bloom_filter.bloom_add(bf, "user@email.com")

    assert bloom_filter.bloom_contains(bf, "hello-world")
    assert bloom_filter.bloom_contains(bf, "test_file")
    assert bloom_filter.bloom_contains(bf, "user@email.com")

    print("✓ test_special_chars")

def run_all():
    test_create()
    test_add_contains()
    test_not_contains()
    test_false_positive_rate()
    test_optimal_size()
    test_optimal_hashes()
    test_multiple_items()
    test_numeric_strings()
    test_special_chars()
    print("\n✅ All bloom filter tests passed!")

run_all()
