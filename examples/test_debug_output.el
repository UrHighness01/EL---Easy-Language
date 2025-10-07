asyncio = py_import("asyncio")

# Minimal test case
async def test(x):
    print("Inside test, about to sleep")
    print("x value:", x)
    await asyncio.sleep(0.01)
    print("After sleep, x value:", x)
    return "Result: " + x

async def main():
    print("Creating coroutine...")
    coro = test("hello")
    print("Coroutine created:", coro)
    print("About to gather...")
    result = await gather(coro)
    print("Gather complete")
    return result

r = await main()
print("Final result:", r)
