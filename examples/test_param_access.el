# Test parameter access patterns
asyncio = py_import("asyncio")

print("Test 1: Using parameter directly")
async def test1(x):
    return x

async def run1():
    c1 = test1(5)
    c2 = test1(10)
    return await gather(c1, c2)

try:
    r1 = await run1()
    print("  Success:", r1)
except Exception as e:
    print("  Failed:", e)

print("\nTest 2: Using parameter in expression")
async def test2(x):
    return x + 100

async def run2():
    c1 = test2(5)
    c2 = test2(10)
    return await gather(c1, c2)

try:
    r2 = await run2()
    print("  Success:", r2)
except Exception as e:
    print("  Failed:", e)

print("\nTest 3: Using parameter in function call")
async def test3(x):
    return str(x)

async def run3():
    c1 = test3(5)
    c2 = test3(10)
    return await gather(c1, c2)

try:
    r3 = await run3()
    print("  Success:", r3)
except Exception as e:
    print("  Failed:", e)
