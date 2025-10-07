# Test from inside async function
asyncio = py_import("asyncio")

async def test(x):
    await asyncio.sleep(0.01)
    return x

async def main():
    print("Test: Inside async function")
    r = await gather(test("a"), test("b"))
    print("  Result:", r)
    return r

result = await main()
print("Final:", result)
