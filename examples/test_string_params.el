# Test string vs numeric parameters
asyncio = py_import("asyncio")

print("Test 1: Numeric parameter")
async def num_test(x):
    return x

async def run_num():
    c1 = num_test(5)
    c2 = num_test(10)
    return await gather(c1, c2)

r1 = await run_num()
print("  Success:", r1)

print("\nTest 2: String parameter")
async def str_test(s):
    return s

async def run_str():
    c1 = str_test("hello")
    c2 = str_test("world")
    return await gather(c1, c2)

try:
    r2 = await run_str()
    print("  Success:", r2)
except Exception as e:
    print("  Failed:", e)

print("\nTest 3: String parameter with concat")
async def concat_test(s):
    return "Got: " + s

async def run_concat():
    c1 = concat_test("hello")
    c2 = concat_test("world")
    return await gather(c1, c2)

try:
    r3 = await run_concat()
    print("  Success:", r3)
except Exception as e:
    print("  Failed:", e)
