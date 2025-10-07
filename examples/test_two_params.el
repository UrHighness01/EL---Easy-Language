asyncio = py_import("asyncio")

# Test with TWO parameters
async def my_test(param1, param2):
    await asyncio.sleep(param2)
    return "Result: " + param1

async def run():
    r = await gather(my_test("a", 0.01), my_test("b", 0.01))
    return r

result = await run()
print("Results:", result)
