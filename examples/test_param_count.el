asyncio = py_import("asyncio")

# Test 1: One parameter
async def test_one(x):
    await asyncio.sleep(0.01)
    return x

r1 = await gather(test_one("hello"))
print("One param:", r1)

# Test 2: Two parameters
async def test_two(x, y):
    await asyncio.sleep(0.01)
    return x + " " + y

try:
    r2 = await gather(test_two("hello", "world"))
    print("Two params:", r2)
except Exception as e:
    print("Two params FAILED:", str(e))

# Test 3: Three parameters
async def test_three(x, y, z):
    await asyncio.sleep(0.01)
    return x + " " + y + " " + z

try:
    r3 = await gather(test_three("a", "b", "c"))
    print("Three params:", r3)
except Exception as e:
    print("Three params FAILED:", str(e))
