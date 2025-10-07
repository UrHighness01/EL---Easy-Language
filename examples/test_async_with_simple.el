# Simple test of async with

asyncio = py_import("asyncio")

async def test():
    lock = asyncio.Lock()
    print("Lock:", lock)

    async with lock:
        print("Inside lock")

    print("Outside lock")

await test()
