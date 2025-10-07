# Test creating coroutines separately vs inline
asyncio = py_import("asyncio")

async def test(x):
    await asyncio.sleep(0.01)
    return x

print("Test A: Create coroutines separately, then gather")
c1 = test("a")
c2 = test("b")
r_a = await gather(c1, c2)
print("  Result:", r_a)

print("\nTest B: Inline coroutine creation in gather")
r_b = await gather(test("c"), test("d"))
print("  Result:", r_b)
