asyncio = py_import("asyncio")

async def my_fetch(name, delay):
    await asyncio.sleep(delay)
    return "Result: " + name

async def test():
    r = await gather(my_fetch("a", 0.1), my_fetch("b", 0.1), my_fetch("c", 0.1))
    return r

result = await test()
print("Results:", result)
