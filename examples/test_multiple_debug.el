asyncio = py_import("asyncio")

# Minimal test case with MULTIPLE coroutines
async def test(x):
    print("Inside test with x =", x)
    await asyncio.sleep(0.01)
    print("After sleep, x =", x)
    return "Result: " + x

async def main():
    print("Creating coroutines...")
    coro1 = test("a")
    coro2 = test("b")
    print("Coroutines created")
    print("About to gather...")
    result = await gather(coro1, coro2)
    print("Gather complete")
    return result

r = await main()
print("Final result:", r)
