# Async/Await Guide

EL provides full support for asynchronous programming with `async`/`await` syntax, enabling you to write concurrent code that's both readable and efficient.

## Table of Contents

- [Overview](#overview)
- [Async Functions](#async-functions)
- [Await Expressions](#await-expressions)
- [Concurrency with gather()](#concurrency-with-gather)
- [Exception Handling](#exception-handling)
- [Async Iterators](#async-iterators)
- [Async Context Managers](#async-context-managers)
- [Best Practices](#best-practices)
- [Examples](#examples)

## Overview

Async/await allows you to write asynchronous code that looks like synchronous code, making it easier to understand and maintain. EL's implementation uses Python's `asyncio` under the hood, ensuring compatibility with Python's async ecosystem.

**Key Features:**
- ✅ `async def` - Define async functions
- ✅ `await` - Wait for async operations
- ✅ `gather()` - Run multiple coroutines concurrently
- ✅ Nested async calls
- ✅ Full exception handling (try/except/else/finally)
- ✅ `async for` - Async iteration (parsed, runtime support in development)
- ✅ `async with` - Async context managers (parsed, runtime support in development)

## Async Functions

Define an async function using `async def`:

```el
async def fetch_data(url):
    # Async operations here
    return await http_get(url)
```

**Important:**
- Async functions always return a coroutine object
- You must use `await` to get the actual result
- Async functions can only be called from other async functions or top-level await

### Top-Level Await

EL supports top-level `await` for convenience:

```el
# Direct await at module level
result = await fetch_data("https://api.example.com")
print(result)
```

## Await Expressions

Use `await` to wait for an async operation:

```el
async def process():
    # Wait for a single operation
    data = await fetch_data()
    
    # Nested awaits work perfectly
    result = await transform(await fetch_data())
    
    return result
```

**Rules:**
- `await` can only be used inside `async def` functions or at the top level
- You cannot await non-coroutine values (will raise `RuntimeErrorEL`)

## Concurrency with gather()

The `gather()` builtin runs multiple coroutines concurrently:

```el
async def fetch_multiple():
    # Run three fetches concurrently
    results = await gather(
        fetch_data("url1"),
        fetch_data("url2"),
        fetch_data("url3")
    )
    return results
```

**Benefits:**
- Runs coroutines in parallel, not sequentially
- Returns results in the same order as arguments
- Much faster than sequential awaits

### Sequential vs Concurrent

```el
# ❌ Sequential (slow) - takes 3 seconds if each takes 1 second
async def slow():
    r1 = await fetch("url1")  # 1 second
    r2 = await fetch("url2")  # 1 second
    r3 = await fetch("url3")  # 1 second
    return [r1, r2, r3]

# ✅ Concurrent (fast) - takes 1 second total
async def fast():
    return await gather(
        fetch("url1"),
        fetch("url2"),
        fetch("url3")
    )
```

## Exception Handling

Full exception handling works in async context:

```el
async def safe_fetch(url):
    try:
        data = await fetch_data(url)
        return data
    except HttpError as e:
        print("HTTP error:", e)
        return null
    except Exception as e:
        print("Unexpected error:", e)
        raise
    finally:
        print("Cleanup")
```

**Supported:**
- ✅ `try`/`except` blocks
- ✅ `except Type as name` - Named exception handlers
- ✅ `else` blocks - Run when no exception occurs
- ✅ `finally` blocks - Always executed
- ✅ Re-raising exceptions with `raise`
- ✅ Catch-all handlers with `except Exception`

## Async Iterators

Async iterators allow you to iterate over async data sources:

```el
async def process_stream():
    async for item in fetch_stream():
        print(item)
```

**To implement an async iterator:**

```el
class AsyncCounter:
    def __init__(self, max):
        self.max = max
        self.current = 0
    
    def __aiter__(self):
        return self
    
    async def __anext__(self):
        if self.current >= self.max:
            raise StopAsyncIteration()
        
        value = self.current
        self.current = self.current + 1
        
        # Simulate async work
        await sleep(0.1)
        
        return value

# Use it
async def count():
    async for n in AsyncCounter(5):
        print(n)
```

**Status:** Parsing complete, runtime support in development.

## Async Context Managers

Async context managers handle async setup/cleanup:

```el
async def use_resource():
    async with open_connection("db://localhost") as conn:
        data = await conn.query("SELECT * FROM users")
        return data
```

**To implement an async context manager:**

```el
class AsyncConnection:
    def __init__(self, url):
        self.url = url
        self.conn = null
    
    async def __aenter__(self):
        # Async setup
        self.conn = await connect(self.url)
        return self.conn
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # Async cleanup
        if self.conn:
            await self.conn.close()
        return false  # Don't suppress exceptions
```

**Status:** Parsing complete, runtime support in development.

## Best Practices

### 1. Always Await Coroutines

```el
# ❌ Wrong - returns a coroutine object
result = fetch_data()

# ✅ Right - gets the actual result
result = await fetch_data()
```

### 2. Use gather() for Concurrency

```el
# ❌ Sequential execution
results = []
for url in urls:
    data = await fetch(url)
    results = results + [data]

# ✅ Concurrent execution
coroutines = [fetch(url) for url in urls]
results = await gather(*coroutines)
```

### 3. Handle Exceptions Properly

```el
# ✅ Always handle potential errors
async def safe_operation():
    try:
        return await risky_operation()
    except Exception as e:
        print("Error:", e)
        return null
```

### 4. Use Finally for Cleanup

```el
# ✅ Ensure cleanup happens
async def use_resource():
    resource = await acquire()
    try:
        return await process(resource)
    finally:
        await release(resource)
```

### 5. Avoid Blocking Operations

```el
# ❌ Don't use blocking sleep
import time
async def bad():
    time.sleep(1)  # Blocks the event loop!

# ✅ Use async sleep
async def good():
    await asyncio.sleep(1)  # Yields to event loop
```

## Examples

### Example 1: Simple Async Function

```el
async def greet(name):
    await asyncio.sleep(0.1)
    return "Hello, " + name + "!"

# Top-level await
message = await greet("World")
print(message)  # "Hello, World!"
```

### Example 2: Nested Async Calls

```el
async def inner(x):
    await asyncio.sleep(0.1)
    return x * 2

async def middle(x):
    result = await inner(x)
    return result + 10

async def outer(x):
    result = await middle(x)
    return result * 3

# Use it
final = await outer(5)
print(final)  # ((5 * 2) + 10) * 3 = 60
```

### Example 3: Concurrent Tasks with gather()

```el
async def task1():
    await asyncio.sleep(0.2)
    return "Task 1 done"

async def task2():
    await asyncio.sleep(0.1)
    return "Task 2 done"

async def task3():
    await asyncio.sleep(0.15)
    return "Task 3 done"

# Run all three concurrently
results = await gather(task1(), task2(), task3())
print(results)  # ["Task 1 done", "Task 2 done", "Task 3 done"]
```

### Example 4: Exception Handling

```el
async def divide(a, b):
    if b == 0:
        raise ValueError("Cannot divide by zero")
    await asyncio.sleep(0.1)
    return a / b

async def safe_divide(a, b):
    try:
        result = await divide(a, b)
        print("Success:", result)
        return result
    except ValueError as e:
        print("Error:", e)
        return null
    finally:
        print("Division attempt completed")

# Use it
result = await safe_divide(10, 2)   # Success: 5.0
result = await safe_divide(10, 0)   # Error: Cannot divide by zero
```

### Example 5: Real-World HTTP Example (with FFI)

```el
# Import Python's aiohttp for async HTTP
aiohttp = py_import("aiohttp")

async def fetch_json(url):
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            return await response.json()

async def fetch_multiple_apis():
    # Fetch from multiple APIs concurrently
    results = await gather(
        fetch_json("https://api.github.com/users/github"),
        fetch_json("https://api.github.com/users/microsoft"),
        fetch_json("https://api.github.com/users/google")
    )
    return results

# Get all results
data = await fetch_multiple_apis()
for user in data:
    print(user["login"], "-", user["public_repos"], "repos")
```

### Example 6: Discord Bot (Coming Soon)

```el
# Discord bot example - demonstrates real-world async usage
discord = py_import("discord")

client = discord.Client()

async def on_ready():
    print("Bot is ready!")
    print("Logged in as:", client.user)

async def on_message(message):
    # Ignore own messages
    if message.author == client.user:
        return
    
    # Respond to !ping
    if message.content == "!ping":
        await message.channel.send("Pong!")
    
    # Respond to !users
    if message.content == "!users":
        count = len(message.guild.members)
        await message.channel.send("Total users: " + str(count))

# Set up event handlers
client.event(on_ready)
client.event(on_message)

# Run the bot
await client.start("YOUR_BOT_TOKEN")
```

## Performance Tips

1. **Use gather() liberally** - It's the key to async performance
2. **Avoid sequential awaits** - When operations are independent, run them concurrently
3. **Don't mix blocking and async** - Use async versions of all I/O operations
4. **Keep async functions small** - Easier to reason about and test
5. **Profile your code** - Use timing to find bottlenecks

## Testing Async Code

```el
# Test async functions in test files
async def test_fetch_data():
    result = await fetch_data("test_url")
    assert result != null

async def test_concurrent_operations():
    results = await gather(
        operation1(),
        operation2(),
        operation3()
    )
    assert len(results) == 3
```

## Common Pitfalls

### 1. Forgetting to await

```el
# ❌ Returns a coroutine, not the result
data = fetch_data()

# ✅ Gets the actual result
data = await fetch_data()
```

### 2. Using blocking operations

```el
# ❌ Blocks the entire event loop
import time
async def bad():
    time.sleep(1)

# ✅ Yields to event loop
async def good():
    await asyncio.sleep(1)
```

### 3. Not using gather() for concurrency

```el
# ❌ Sequential (slow)
r1 = await fetch(url1)
r2 = await fetch(url2)

# ✅ Concurrent (fast)
r1, r2 = await gather(fetch(url1), fetch(url2))
```

## Current Status

**Production Ready:**
- ✅ async def functions
- ✅ await expressions
- ✅ Nested async calls
- ✅ gather() for concurrency
- ✅ Exception handling (try/except/else/finally)
- ✅ Top-level await

**In Development:**
- ⏳ Async standard library (HTTP, WebSockets, files)

**Implemented:**
- ✅ Async generators (async def with yield)
    - Note: current implementation collects yields upfront to keep execution simple and deterministic; this means infinite async generators and concurrent iteration over multiple async generators aren't supported yet. Future work will add streaming behavior.
- ⏳ AsyncIO event loop configuration
- ⏳ Async debugging enhancements

## See Also

- [Language Specification](language.md)
- [FFI Guide](ffi.md) - For using Python's async libraries
- [Examples](../examples/) - More async examples
- Python asyncio documentation - For understanding async concepts
