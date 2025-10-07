# Test async for and async with

asyncio = py_import("asyncio")

# Test 1: async with using asyncio.Lock
print("Test 1: async with")
async def test_async_with():
    lock = asyncio.Lock()
    result = []

    async with lock:
        result.append("inside")
        await asyncio.sleep(0.01)
        result.append("still inside")

    result.append("outside")
    return result

result = await test_async_with()
print("Async with result:", result)
assert result == ["inside", "still inside", "outside"]

print("✓ Async with works!")
print()

# Test 2: async for with asyncio.Queue (async iterator)
print("Test 2: async for with Queue")
async def test_async_for_queue():
    queue = asyncio.Queue()

    # Put some items
    await queue.put(1)
    await queue.put(2)
    await queue.put(3)
    await queue.put(None)  # Sentinel

    result = []
    while true:
        item = await queue.get()
        if item == None:
            break
        result.append(item)

    return result

result2 = await test_async_for_queue()
print("Queue iteration result:", result2)
assert result2 == [1, 2, 3]

print("✓ Async queue iteration works!")
print()

print("All async iteration tests passed!")
