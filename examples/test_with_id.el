asyncio = py_import("asyncio")

async def fetch_data(id, delay):
    await asyncio.sleep(delay)
    return "Result: " + str(id)

async def test():
    r = await gather(fetch_data("a", 0.1), fetch_data("b", 0.1), fetch_data("c", 0.1))
    return r

result = await test()
print("Results:", result)
