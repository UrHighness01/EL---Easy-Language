# Test simple async patterns
asyncio = py_import("asyncio")
time = py_import("time")

# Helper function for rounding
def round_to(value, digits):
    factor = 10 ** digits
    return int(value * factor + 0.5) / factor

print("Testing pattern 3...")

async def my_fetch(name, delay):
    await asyncio.sleep(delay)
    return "Result: " + name

# Test gather
r = await gather(my_fetch("a", 0.1), my_fetch("b", 0.1), my_fetch("c", 0.1))
print("Got results:", len(r))
for item in r:
    print(" -", item)

print("Done!")
