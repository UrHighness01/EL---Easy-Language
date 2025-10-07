# Simple async test with debug output
print("Starting async test...")

async def greet(name):
    print("Inside greet function")
    return "Hello, " + name

print("Calling greet...")
result = await greet("World")
print("Result:", result)
print("Done!")
