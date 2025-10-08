import deque

print("Testing deque module...")

# Test 1: Basic creation and append
print("\nTest 1: Basic creation and append")
d = deque.deque_empty()
deque.appendright(d, 1)
deque.appendright(d, 2)
deque.appendright(d, 3)
lst = deque.tolist(d)
print("After appendright 1,2,3:", lst)
assert lst == [1, 2, 3], "Should have [1, 2, 3]"
print("✓ Basic appendright works")

# Test 2: Append left
print("\nTest 2: Append left")
d = deque.deque_empty()
deque.appendleft(d, 1)
deque.appendleft(d, 2)
deque.appendleft(d, 3)
lst = deque.tolist(d)
print("After appendleft 1,2,3:", lst)
assert lst == [3, 2, 1], "Should have [3, 2, 1]"
print("✓ Append left works")

# Test 3: Mixed append
print("\nTest 3: Mixed append")
d = deque.deque_empty()
deque.appendright(d, 1)
deque.appendleft(d, 2)
deque.appendright(d, 3)
deque.appendleft(d, 4)
lst = deque.tolist(d)
print("After mixed appends:", lst)
assert lst == [4, 2, 1, 3], "Should have [4, 2, 1, 3]"
print("✓ Mixed append works")

# Test 4: Pop right
print("\nTest 4: Pop right")
d = deque.deque([1, 2, 3, 4])
v1 = deque.popright(d)
v2 = deque.popright(d)
print("Popped from right:", v1, v2)
assert v1 == 4, "Should pop 4"
assert v2 == 3, "Should pop 3"
assert deque.tolist(d) == [1, 2], "Should have [1, 2] remaining"
print("✓ Pop right works")

# Test 5: Pop left
print("\nTest 5: Pop left")
d = deque.deque([1, 2, 3, 4])
v1 = deque.popleft(d)
v2 = deque.popleft(d)
print("Popped from left:", v1, v2)
assert v1 == 1, "Should pop 1"
assert v2 == 2, "Should pop 2"
assert deque.tolist(d) == [3, 4], "Should have [3, 4] remaining"
print("✓ Pop left works")

# Test 6: Peek
print("\nTest 6: Peek")
d = deque.deque([1, 2, 3])
left = deque.peekleft(d)
right = deque.peekright(d)
print("Peek left:", left, "Peek right:", right)
assert left == 1, "Peek left should be 1"
assert right == 3, "Peek right should be 3"
assert deque.lendeque(d) == 3, "Size should not change"
print("✓ Peek works")

# Test 7: Length
print("\nTest 7: Length")
d = deque.deque([1, 2, 3, 4, 5])
assert deque.lendeque(d) == 5, "Length should be 5"
deque.popright(d)
assert deque.lendeque(d) == 4, "Length should be 4"
deque.popleft(d)
assert deque.lendeque(d) == 3, "Length should be 3"
print("✓ Length works")

# Test 8: Extend
print("\nTest 8: Extend")
d = deque.deque([1, 2])
deque.extendright(d, [3, 4, 5])
assert deque.tolist(d) == [1, 2, 3, 4, 5], "Extend right failed"
d = deque.deque([3, 4])
deque.extendleft(d, [1, 2])
assert deque.tolist(d) == [1, 2, 3, 4], "Extend left failed"
print("✓ Extend works")

# Test 9: Rotate
print("\nTest 9: Rotate")
d = deque.deque([1, 2, 3, 4, 5])
deque.rotate(d, 2)
assert deque.tolist(d) == [4, 5, 1, 2, 3], "Rotate right by 2 failed"
deque.rotate(d, -2)
assert deque.tolist(d) == [1, 2, 3, 4, 5], "Rotate left by 2 failed"
print("✓ Rotate works")

# Test 10: Clear
print("\nTest 10: Clear")
d = deque.deque([1, 2, 3])
deque.cleardeque(d)
assert deque.lendeque(d) == 0, "Clear failed"
assert deque.tolist(d) == [], "Should be empty"
print("✓ Clear works")

# Test 11: Reverse
print("\nTest 11: Reverse")
d = deque.deque([1, 2, 3, 4, 5])
deque.reversedeque(d)
assert deque.tolist(d) == [5, 4, 3, 2, 1], "Reverse failed"
print("✓ Reverse works")

# Test 12: Count
print("\nTest 12: Count")
d = deque.deque([1, 2, 3, 2, 4, 2])
cnt = deque.countitem(d, 2)
assert cnt == 3, "Count should be 3"
cnt = deque.countitem(d, 5)
assert cnt == 0, "Count should be 0"
print("✓ Count works")

# Test 13: Remove
print("\nTest 13: Remove")
d = deque.deque([1, 2, 3, 2, 4])
deque.removeitem(d, 2)
assert deque.tolist(d) == [1, 3, 2, 4], "Remove should remove first occurrence"
print("✓ Remove works")

print("\n✅ All deque tests passed!")
