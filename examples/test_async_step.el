# Test async without top-level await
print("Test 1: Regular function")

def regular_greet(name):
    return "Hello, " + name

result1 = regular_greet("World")
print("Regular result:", result1)

print("\nTest 2: Async function definition")

async def async_greet(name):
    print("  Inside async_greet")
    return "Async Hello, " + name

print("Async function defined:", async_greet)

print("\nTest 3: Call async function (returns coroutine)")
coro = async_greet("Async World")
print("Coroutine object:", coro)

print("\nTest 4: Await the coroutine")
try:
    result2 = await async_greet("Async World")
    print("Async result:", result2)
except Exception as e:
    print("Error:", e)

print("\nAll tests complete!")
