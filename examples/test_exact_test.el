async def fetch_data(id):
    return "Data-" + str(id)

async def test():
    coro1 = fetch_data(1)
    coro2 = fetch_data(2)
    coro3 = fetch_data(3)
    results = await gather(coro1, coro2, coro3)
    return results

result = await test()
print("Result:", result)
assert result == ["Data-1", "Data-2", "Data-3"]
print("Success!")
