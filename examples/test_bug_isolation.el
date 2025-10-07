# Comprehensive async parameter bug investigation
asyncio = py_import("asyncio")

print("=== Testing Async Parameter Capture Bug ===\n")

# Test 1: Single parameter, top-level await
print("Test 1: Single param, top-level await")
async def test1(x):
    await asyncio.sleep(0.01)
    return x

try:
    r1 = await gather(test1("a"), test1("b"))
    print("  ✓ Success:", r1)
except Exception as e:
    print("  ✗ Failed:", str(e))

# Test 2: Two parameters, top-level await
print("\nTest 2: Two params, top-level await")
async def test2(x, y):
    await asyncio.sleep(0.01)
    return x + str(y)

try:
    r2 = await gather(test2("a", 1), test2("b", 2))
    print("  ✓ Success:", r2)
except Exception as e:
    print("  ✗ Failed:", str(e))

# Test 3: Two params with both used, top-level
print("\nTest 3: Two params both used, top-level await")
async def test3(x, y):
    await asyncio.sleep(y)
    return "Result: " + x

try:
    r3 = await gather(test3("a", 0.01), test3("b", 0.01))
    print("  ✓ Success:", r3)
except Exception as e:
    print("  ✗ Failed:", str(e))

# Test 4: Inside async function
print("\nTest 4: Two params, inside async function")
async def test4_inner(x, y):
    await asyncio.sleep(y)
    return "Result: " + x

async def test4_outer():
    return await gather(test4_inner("a", 0.01), test4_inner("b", 0.01))

try:
    r4 = await test4_outer()
    print("  ✓ Success:", r4)
except Exception as e:
    print("  ✗ Failed:", str(e))

# Test 5: Multiple awaits in sequence with 2 params
print("\nTest 5: Sequential awaits with 2 params")
async def test5(x, y):
    await asyncio.sleep(y)
    return x + str(y)

try:
    r5a = await test5("a", 0.01)
    r5b = await test5("b", 0.02)
    print("  ✓ Success:", [r5a, r5b])
except Exception as e:
    print("  ✗ Failed:", str(e))

# Test 6: Create coroutines first, then gather
print("\nTest 6: Create coroutines first, then gather")
async def test6(x, y):
    await asyncio.sleep(y)
    return x + str(y)

try:
    c1 = test6("a", 0.01)
    c2 = test6("b", 0.01)
    r6 = await gather(c1, c2)
    print("  ✓ Success:", r6)
except Exception as e:
    print("  ✗ Failed:", str(e))

# Test 7: Inline call in gather with string concatenation
print("\nTest 7: Inline in gather with string concat")
async def test7(name, delay):
    await asyncio.sleep(delay)
    result = "Data from " + name
    return result

try:
    r7 = await gather(test7("API1", 0.01), test7("API2", 0.01), test7("API3", 0.01))
    print("  ✓ Success:", r7)
except Exception as e:
    print("  ✗ Failed:", str(e))

print("\n=== Test Complete ===")
