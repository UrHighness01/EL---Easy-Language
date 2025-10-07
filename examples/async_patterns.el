# Async Patterns and Best Practices
#
# This file demonstrates common async patterns and best practices in EL.
# Run: el run examples/async_patterns.el

asyncio = py_import("asyncio")

print("=== Async Patterns Demo ===\n")

# ============================================================================
# Pattern 1: Simple Async Function
# ============================================================================

async def pattern_1_simple():
    print("Pattern 1: Simple async function")

    async def greet(name):
        await asyncio.sleep(0.1)
        return "Hello, " + name + "!"

    message = await greet("Alice")
    print("  Result:", message)
    print()

await pattern_1_simple()

# ============================================================================
# Pattern 2: Nested Async Calls
# ============================================================================

async def pattern_2_nested():
    print("Pattern 2: Nested async calls")

    async def fetch_user(user_id):
        await asyncio.sleep(0.05)
        return ("user", user_id, "User " + str(user_id))

    async def fetch_user_posts(user_id):
        await asyncio.sleep(0.05)
        return [
            ("post", 1, "First post"),
            ("post", 2, "Second post")
        ]

    async def get_user_with_posts(user_id):
        # Fetch user first
        user_tuple = await fetch_user(user_id)

        # Then fetch their posts
        posts = await fetch_user_posts(user_id)

        # Return combined result
        return (user_tuple, posts)

    result = await get_user_with_posts(123)
    user_data = result[0]
    posts_data = result[1]

    print("  User:", user_data[2])
    print("  Posts:", len(posts_data))
    print()

await pattern_2_nested()

# ============================================================================
# Pattern 3: Concurrent Operations with gather()
# ============================================================================

async def pattern_3_concurrent():
    print("Pattern 3: Concurrent operations (faster than sequential)")

    async def fetch_data(source, delay):
        await asyncio.sleep(delay)
        return "Data from " + source

    # Sequential approach (slow)
    import time
    start = time.time()
    r1 = await fetch_data("API 1", 0.1)
    r2 = await fetch_data("API 2", 0.1)
    r3 = await fetch_data("API 3", 0.1)
    sequential_time = time.time() - start

    print("  Sequential time:", round(sequential_time, 2), "seconds")

    # Concurrent approach with gather() (fast)
    start = time.time()
    results = await gather(
        fetch_data("API 1", 0.1),
        fetch_data("API 2", 0.1),
        fetch_data("API 3", 0.1)
    )
    concurrent_time = time.time() - start

    print("  Concurrent time:", round(concurrent_time, 2), "seconds")
    print("  Speedup:", round(sequential_time / concurrent_time, 1), "x faster")
    print("  Results:", len(results), "items")
    print()

await pattern_3_concurrent()

# ============================================================================
# Pattern 4: Exception Handling in Async Context
# ============================================================================

async def pattern_4_exceptions():
    print("Pattern 4: Exception handling")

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
            print("  ValueError with", value, ":", e)
            return null
        except ZeroDivisionError as e:
            print("  ZeroDivisionError with", value, ":", e)
            return null
        except Exception as e:
            print("  Unexpected error:", e)
            raise
        finally:
            print("    (cleanup for", value, "completed)")

    # Test with various values
    await safe_operation(10)    # Success
    await safe_operation(0)     # ZeroDivisionError
    await safe_operation(-5)    # ValueError
    print()

await pattern_4_exceptions()

# ============================================================================
# Pattern 5: Concurrent Error Handling
# ============================================================================

async def pattern_5_concurrent_errors():
    print("Pattern 5: Handling errors in concurrent operations")

    async def task(n):
        await asyncio.sleep(0.05)
        if n == 3:
            raise ValueError("Task 3 always fails")
        return n * 2

    # Try to run tasks concurrently
    try:
        results = await gather(
            task(1),
            task(2),
            task(3),  # This will fail
            task(4)
        )
        print("  All tasks succeeded:", results)
    except ValueError as e:
        print("  Caught error from concurrent tasks:", e)
    print()

await pattern_5_concurrent_errors()

# ============================================================================
# Pattern 6: Retry Logic
# ============================================================================

async def pattern_6_retry():
    print("Pattern 6: Retry logic with backoff")

    attempts = 0

    async def flaky_operation():
        # Simulate operation that fails the first 2 times
        attempts_copy = attempts
        if attempts_copy < 2:
            raise ConnectionError("Connection failed")
        return "Success!"

    async def retry_with_backoff(max_retries):
        local_attempts = 0
        delay = 0.1

        while local_attempts < max_retries:
            try:
                # Increment global counter (simulating external state)
                global attempts
                attempts = attempts + 1

                result = await flaky_operation()
                print("  Succeeded on attempt", local_attempts + 1)
                return result
            except ConnectionError as e:
                local_attempts = local_attempts + 1
                if local_attempts >= max_retries:
                    print("  Failed after", max_retries, "attempts")
                    raise

                print("  Attempt", local_attempts, "failed, retrying in", delay, "seconds...")
                await asyncio.sleep(delay)
                delay = delay * 2  # Exponential backoff

        return null

    result = await retry_with_backoff(3)
    print("  Final result:", result)
    print()

await pattern_6_retry()

# ============================================================================
# Pattern 7: Timeout Pattern
# ============================================================================

async def pattern_7_timeout():
    print("Pattern 7: Timeout pattern")

    async def slow_operation():
        await asyncio.sleep(2.0)  # Takes 2 seconds
        return "Completed"

    async def with_timeout(coro, timeout_seconds):
        try:
            # Use asyncio.wait_for for timeout
            result = await asyncio.wait_for(coro, timeout=timeout_seconds)
            return result
        except asyncio.TimeoutError:
            print("  Operation timed out after", timeout_seconds, "seconds")
            return null

    # This will timeout
    result = await with_timeout(slow_operation(), 0.5)
    print("  Result:", result)
    print()

await pattern_7_timeout()

# ============================================================================
# Pattern 8: Task Cancellation
# ============================================================================

async def pattern_8_cancellation():
    print("Pattern 8: Task cancellation")

    async def long_running_task():
        try:
            print("  Task started...")
            await asyncio.sleep(5.0)
            print("  Task completed")
            return "Done"
        except asyncio.CancelledError:
            print("  Task was cancelled!")
            raise

    # Create a task
    task = asyncio.create_task(long_running_task())

    # Let it run briefly
    await asyncio.sleep(0.2)

    # Cancel it
    task.cancel()

    # Wait for it to handle cancellation
    try:
        await task
    except asyncio.CancelledError:
        print("  Cancellation handled")

    print()

await pattern_8_cancellation()

# ============================================================================
# Pattern 9: Producer-Consumer Pattern
# ============================================================================

async def pattern_9_producer_consumer():
    print("Pattern 9: Producer-consumer with async queue")

    # Use Python's asyncio.Queue
    queue = asyncio.Queue()

    async def producer(queue, items):
        for item in items:
            print("  Producing:", item)
            await queue.put(item)
            await asyncio.sleep(0.1)
        # Signal end with None
        await queue.put(null)

    async def consumer(queue):
        consumed = []
        while true:
            item = await queue.get()
            if item == null:  # End signal
                break
            print("  Consuming:", item)
            consumed = consumed + [item]
            await asyncio.sleep(0.05)
        return consumed

    # Run producer and consumer concurrently
    items = ["apple", "banana", "cherry"]
    results = await gather(
        producer(queue, items),
        consumer(queue)
    )

    print("  Consumed items:", results[1])
    print()

await pattern_9_producer_consumer()

# ============================================================================
# Pattern 10: Rate Limiting
# ============================================================================

async def pattern_10_rate_limiting():
    print("Pattern 10: Rate limiting")

    async def rate_limited_fetch(url, semaphore):
        # Acquire semaphore (limits concurrent operations)
        async with semaphore:
            print("  Fetching:", url)
            await asyncio.sleep(0.1)  # Simulate fetch
            return "Data from " + url

    # Limit to 2 concurrent operations
    semaphore = asyncio.Semaphore(2)

    urls = ["url1", "url2", "url3", "url4", "url5"]

    # Create tasks with rate limiting
    tasks = []
    for url in urls:
        tasks = tasks + [rate_limited_fetch(url, semaphore)]

    # Run all with limit of 2 concurrent
    import time
    start = time.time()
    results = await gather(*tasks)
    elapsed = time.time() - start

    print("  Fetched", len(results), "URLs in", round(elapsed, 2), "seconds")
    print("  (with max 2 concurrent requests)")
    print()

await pattern_10_rate_limiting()

# ============================================================================
# Summary
# ============================================================================

print("=== Summary ===")
print("✅ All async patterns demonstrated successfully!")
print("")
print("Key Takeaways:")
print("1. Use async/await for I/O-bound operations")
print("2. Use gather() for concurrent operations")
print("3. Always handle exceptions in async code")
print("4. Use timeouts to prevent hanging operations")
print("5. Implement retry logic with exponential backoff")
print("6. Use semaphores for rate limiting")
print("7. Leverage Python's asyncio utilities via FFI")
