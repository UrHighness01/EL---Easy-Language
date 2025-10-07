// Test async generators

import asyncio

async def count_up(n) {
    let i = 0
    while i < n {
        yield i
        i = i + 1
    }
}

async def main() {
    print("Testing async generator...")

    // Use async for to iterate
    async for num in count_up(5) {
        print(f"Got: {num}")
    }

    print("Done!")
}

asyncio.run(main())
