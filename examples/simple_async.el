# Simple async test
async def greet(name):
    return "Hello, " + name

result = await greet("World")
print(result)
