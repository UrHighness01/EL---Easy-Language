import counter

print("Testing Counter module...")

# Test 1: Basic creation and counting
print("\nTest 1: Basic creation")
c = counter.Counter(["a", "b", "c", "a", "b", "a"])
assert counter.get_count(c, "a") == 3, "Count of 'a' should be 3"
assert counter.get_count(c, "b") == 2, "Count of 'b' should be 2"
assert counter.get_count(c, "c") == 1, "Count of 'c' should be 1"
assert counter.get_count(c, "d") == 0, "Count of 'd' should be 0"
print("✓ Basic creation works")

# Test 2: Increment
print("\nTest 2: Increment")
c = counter.Counter_empty()
counter.increment(c, "x")
counter.increment(c, "x")
counter.increment(c, "y")
assert counter.get_count(c, "x") == 2, "Count of 'x' should be 2"
assert counter.get_count(c, "y") == 1, "Count of 'y' should be 1"
print("✓ Increment works")

# Test 3: Update
print("\nTest 3: Update")
c = counter.Counter(["a", "b"])
counter.update_counts(c, ["a", "c", "c"])
assert counter.get_count(c, "a") == 2, "Count of 'a' should be 2"
assert counter.get_count(c, "b") == 1, "Count of 'b' should be 1"
assert counter.get_count(c, "c") == 2, "Count of 'c' should be 2"
print("✓ Update works")

# Test 4: Most common
print("\nTest 4: Most common")
c = counter.Counter(["a", "b", "c", "a", "b", "a", "d", "d", "d", "d"])
mc = counter.most_common(c, 2)
print("Most common 2:", mc)
assert len(mc) == 2, "Should have 2 items"
assert mc[0][0] == "d", "Most common should be 'd'"
assert mc[0][1] == 4, "Count should be 4"
assert mc[1][0] == "a", "Second most common should be 'a'"
assert mc[1][1] == 3, "Count should be 3"
print("✓ Most common works")

# Test 5: Elements
print("\nTest 5: Elements")
c = counter.Counter(["a", "b", "a"])
elems = counter.elements(c)
print("Elements:", elems)
assert len(elems) == 3, "Should have 3 elements"
assert "a" in elems, "Should contain 'a'"
assert "b" in elems, "Should contain 'b'"
print("✓ Elements works")

# Test 6: Total
print("\nTest 6: Total")
c = counter.Counter(["a", "b", "c", "a", "b"])
t = counter.total(c)
assert t == 5, "Total should be 5"
print("✓ Total works")

# Test 7: Set count
print("\nTest 7: Set count")
c = counter.Counter_empty()
counter.set_count(c, "x", 10)
assert counter.get_count(c, "x") == 10, "Count should be 10"
print("✓ Set count works")

# Test 8: Clear
print("\nTest 8: Clear")
c = counter.Counter(["a", "b", "c"])
counter.clear_counter(c)
assert counter.total(c) == 0, "Total should be 0"
print("✓ Clear works")

# Test 9: Copy
print("\nTest 9: Copy")
c1 = counter.Counter(["a", "b", "a"])
c2 = counter.copy_counter(c1)
assert counter.get_count(c2, "a") == 2, "Copy should have same counts"
assert counter.get_count(c2, "b") == 1, "Copy should have same counts"
counter.increment(c2, "c")
assert counter.get_count(c1, "c") == 0, "Original should not be affected"
assert counter.get_count(c2, "c") == 1, "Copy should be independent"
print("✓ Copy works")

# Test 10: Subtract
print("\nTest 10: Subtract")
c = counter.Counter(["a", "a", "a", "b", "b"])
counter.subtract_counts(c, ["a", "b", "b"])
assert counter.get_count(c, "a") == 2, "Should have 2 'a' after subtraction"
assert counter.get_count(c, "b") == 0, "Should have 0 'b' after subtraction"
print("✓ Subtract works")

# Test 11: Keys, values, items
print("\nTest 11: Keys, values, items")
c = counter.Counter(["a", "b", "a"])
k = counter.counter_keys(c)
v = counter.counter_values(c)
it = counter.counter_items(c)
assert "a" in k, "Keys should contain 'a'"
assert "b" in k, "Keys should contain 'b'"
assert len(it) == 2, "Items should have 2 entries"
print("✓ Keys, values, items work")

print("\n✅ All Counter tests passed!")
