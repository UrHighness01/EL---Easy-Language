asyncio = py_import("asyncio")

# Test 1: Using str() wrapper
async def test1(id):
    return str(id)

async def run1():
    r = await gather(test1("a"), test1("b"))
    return r

r1 = await run1()
print("Test 1 (with str()):", r1)

# Test 2: Direct return
async def test2(id):
    return id

async def run2():
    r = await gather(test2("a"), test2("b"))
    return r

r2 = await run2()
print("Test 2 (direct):", r2)
