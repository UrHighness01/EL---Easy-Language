asyncio = py_import("asyncio")

# Test WITHOUT asyncio.sleep
async def test_no_sleep(x):
    return "Result: " + x

async def main_no_sleep():
    coro1 = test_no_sleep("a")
    coro2 = test_no_sleep("b")
    results = await gather(coro1, coro2)
    return results

r1 = await main_no_sleep()
print("Without sleep:", r1)

# Test WITH asyncio.sleep
async def test_with_sleep(x):
    await asyncio.sleep(0.01)
    return "Result: " + x

async def main_with_sleep():
    coro1 = test_with_sleep("a")
    coro2 = test_with_sleep("b")
    results = await gather(coro1, coro2)
    return results

r2 = await main_with_sleep()
print("With sleep:", r2)
