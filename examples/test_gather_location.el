# Test gather at module level vs inside async function
asyncio = py_import("asyncio")

async def my_func(name):
    await asyncio.sleep(0.01)
    return "Result: " + name

print("Test 1: Create coroutines inside async function")
async def test_inside():
    coro1 = my_func("first")
    coro2 = my_func("second")
    coro3 = my_func("third")
    results = await gather(coro1, coro2, coro3)
    return results

result = await test_inside()
print("Results:", result)
print("Success!")
