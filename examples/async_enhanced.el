# Enhanced Async Features Demo - gather() builtin

print("=== Enhanced Async Features Demo ===")

async def fetch_data(id):
    print("  Fetching data", id)
    return "Data-" + str(id)

async def test_gather():
    coro1 = fetch_data(1)
    coro2 = fetch_data(2)
    coro3 = fetch_data(3)
    results = await gather(coro1, coro2, coro3)
    print("  Results:", results)
    return results

print("Running 3 concurrent fetch operations...")
final = await test_gather()
print("Done! Got:", final)

print("=== Demo Complete ===")



