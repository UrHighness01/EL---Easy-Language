asyncio = py_import("asyncio")

async def test_two(x, y):
    await asyncio.sleep(0.01)
    return x + " " + y

r = await gather(test_two("hello", "world"))
print("Result:", r)
