# Debug closure issue
asyncio = py_import("asyncio")

print("Test 1: Simple call")
async def test1(x):
    await asyncio.sleep(0.01)
    return x + 10

result = await test1(5)
print("Result:", result)

print("\nTest 2: Call with string param")
async def test2(msg):
    await asyncio.sleep(0.01)
    return "Got: " + msg

result = await test2("hello")
print("Result:", result)

print("\nTest 3: Two params")
async def test3(a, b):
    await asyncio.sleep(0.01)
    return a + " + " + b

result = await test3("x", "y")
print("Result:", result)

print("\nTest 4: Call twice sequentially")
r1 = await test2("first")
r2 = await test2("second")
print("R1:", r1)
print("R2:", r2)

print("\nDone - all tests passed!")
