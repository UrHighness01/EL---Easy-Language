# Simple Async Demo - Testing basic async/await

print("=== Simple Async Demo ===")

async def fetch_data(id):
    print("Fetching data", id)
    return "Data-" + str(id)

async def main():
    data1 = await fetch_data(1)
    data2 = await fetch_data(2)
    data3 = await fetch_data(3)
    print("Got data:", data1, data2, data3)
    return [data1, data2, data3]

result = await main()
print("Final result:", result)

print("=== Demo Complete ===")
