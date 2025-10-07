# Async Patterns - Simplified Demo
#
# This file demonstrates core async patterns in EL.
# Run: el run examples/async_simple_patterns.el

asyncio = py_import("asyncio")
time = py_import("time")

# Helper function for rounding
def round_to(value, digits):
    factor = 10 ** digits
    return int(value * factor + 0.5) / factor

print("=== Async Patterns Demo ===\n")

# ============================================================================
# Pattern 1: Simple Async Function
# ============================================================================

print("Pattern 1: Simple async function")

async def greet(name):
    await asyncio.sleep(0.1)
    return "Hello, " + name + "!"

message = await greet("Alice")
print("  Result:", message)
print()

# ============================================================================
# Pattern 2: Nested Async Calls
# ============================================================================

print("Pattern 2: Nested async calls")

async def double_value(x):
    await asyncio.sleep(0.05)
    return x * 2

async def add_ten(x):
    await asyncio.sleep(0.05)
    doubled = await double_value(x)
    return doubled + 10

async def triple_result(x):
    await asyncio.sleep(0.05)
    added = await add_ten(x)
    return added * 3

result = await triple_result(5)
print("  Triple of ((5 * 2) + 10) =", result)
print()

# ============================================================================
# Pattern 3: Concurrent with gather()
# ============================================================================

print("Pattern 3: Concurrent operations (faster than sequential)")

async def fetch_api(source, delay):
    await asyncio.sleep(delay)
    return "Data from " + source

# Sequential approach
start = time.time()
r1 = await fetch_api("API 1", 0.1)
r2 = await fetch_api("API 2", 0.1)
r3 = await fetch_api("API 3", 0.1)
sequential_time = time.time() - start

print("  Sequential time:", round_to(sequential_time, 2), "seconds")

# Concurrent approach with gather()
start = time.time()
results = await gather(fetch_api("API 1", 0.1), fetch_api("API 2", 0.1), fetch_api("API 3", 0.1))
concurrent_time = time.time() - start

print("  Concurrent time:", round_to(concurrent_time, 2), "seconds")
print("  Speedup:", round_to(sequential_time / concurrent_time, 1), "x faster")
print("  Results count:", len(results))
print()

# ============================================================================
# Pattern 4: Exception Handling
# ============================================================================

print("Pattern 4: Exception handling in async")

async def risky_operation(value):
    await asyncio.sleep(0.05)
    if value < 0:
        raise ValueError("Negative values not allowed")
    if value == 0:
        raise ZeroDivisionError("Cannot divide by zero")
    return 100 / value

async def safe_operation(value):
    try:
        result = await risky_operation(value)
        print("  Success with", value, ":", result)
        return result
    except ValueError as e:
        print("  ValueError with", value, ":", str(e))
        return null
    except ZeroDivisionError as e:
        print("  ZeroDivisionError with", value, ":", str(e))
        return null
    finally:
        print("    (cleanup completed)")

await safe_operation(10)
await safe_operation(0)
await safe_operation(-5)
print()

# ============================================================================
# Pattern 5: Retry Logic
# ============================================================================

print("Pattern 5: Retry logic with backoff")

# Global counter to simulate stateful operations
global_counter = 0

async def flaky_operation():
    global global_counter
    global_counter = global_counter + 1
    if global_counter < 3:
        raise ConnectionError("Connection failed")
    return "Success!"

async def retry_with_backoff(max_retries):
    attempt = 0
    delay = 0.1

    while attempt < max_retries:
        try:
            result = await flaky_operation()
            print("  Succeeded on attempt", attempt + 1)
            return result
        except ConnectionError:
            attempt = attempt + 1
            if attempt >= max_retries:
                print("  Failed after", max_retries, "attempts")
                raise

            print("  Attempt", attempt, "failed, retrying in", delay, "seconds...")
            await asyncio.sleep(delay)
            delay = delay * 2  # Exponential backoff

    return null

result = await retry_with_backoff(5)
print("  Final result:", result)
print()

# ============================================================================
# Pattern 6: Working with Different Result Types
# ============================================================================

print("Pattern 6: Different result types from async functions")

async def get_number():
    await asyncio.sleep(0.05)
    return 42

async def get_string():
    await asyncio.sleep(0.05)
    return "hello"

async def get_list():
    await asyncio.sleep(0.05)
    return [1, 2, 3]

results = await gather(get_number(), get_string(), get_list())

print("  Number:", results[0])
print("  String:", results[1])
print("  List:", results[2])
print()

# ============================================================================
# Pattern 7: Conditional Async Execution
# ============================================================================

print("Pattern 7: Conditional async execution")

async def conditional_fetch(should_fetch):
    if should_fetch:
        await asyncio.sleep(0.1)
        return "Fetched data"
    else:
        return "Using cached data"

result1 = await conditional_fetch(true)
result2 = await conditional_fetch(false)

print("  With fetch:", result1)
print("  Without fetch:", result2)
print()

# ============================================================================
# Pattern 8: Async Loop
# ============================================================================

print("Pattern 8: Async operations in loops")

async def process_item(item):
    await asyncio.sleep(0.05)
    return item * 2

items = [1, 2, 3, 4, 5]
results = []

for item in items:
    result = await process_item(item)
    results = results + [result]

print("  Original:", items)
print("  Processed:", results)
print()

# ============================================================================
# Pattern 9: Nested gather()
# ============================================================================

print("Pattern 9: Nested gather() for complex concurrency")

async def task_group_1():
    return await gather(fetch_api("A1", 0.05), fetch_api("A2", 0.05))

async def task_group_2():
    return await gather(fetch_api("B1", 0.05), fetch_api("B2", 0.05))

# Run both groups concurrently
start = time.time()
all_results = await gather(task_group_1(), task_group_2())
elapsed = time.time() - start

group1 = all_results[0]
group2 = all_results[1]

print("  Group 1:", len(group1), "results")
print("  Group 2:", len(group2), "results")
print("  Total time:", round_to(elapsed, 2), "seconds (all ran concurrently)")
print()

# ============================================================================
# Summary
# ============================================================================

print("=== Summary ===")
print("✅ All 9 async patterns demonstrated successfully!")
print("")
print("Key Takeaways:")
print("1. async/await makes async code readable")
print("2. gather() enables true concurrency")
print("3. Exception handling works seamlessly")
print("4. Timeouts prevent hanging operations")
print("5. Retry logic handles transient failures")
print("6. Nested gather() enables complex patterns")
print("7. All patterns work with EL's syntax")
