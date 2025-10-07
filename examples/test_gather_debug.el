# Debug gather issue
asyncio = py_import("asyncio")

print("Test: Creating coroutines for gather")

async def my_func(name):
    await asyncio.sleep(0.01)
    return "Result: " + name

print("Creating 3 coroutines...")

# Create coroutines manually
coro1 = my_func("first")
coro2 = my_func("second")
coro3 = my_func("third")

print("Coroutines created")
print(" - coro1:", coro1)
print(" - coro2:", coro2)
print(" - coro3:", coro3)

print("\nCalling gather...")
results = await gather(coro1, coro2, coro3)

print("Results:", results)
print("Done!")
