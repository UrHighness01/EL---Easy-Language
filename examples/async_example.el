# Async/Await Example in EL Language
# Demonstrates basic async function definition and await expressions

# Simple async function that returns a value
async def fetch_data(url):
    print("Fetching data from", url)
    return "Data from " + url

# Async function that awaits another async function
async def process_data(url):
    print("Processing:", url)
    result = await fetch_data(url)
    print("Got result:", result)
    return result + " (processed)"

# Async function with multiple awaits
async def fetch_multiple():
    data1 = await fetch_data("https://api.example.com/1")
    data2 = await fetch_data("https://api.example.com/2")
    data3 = await fetch_data("https://api.example.com/3")
    return [data1, data2, data3]

# Main async function to test
async def main():
    print("=== Async/Await Demo ===")

    # Single await
    result1 = await fetch_data("https://example.com")
    print("Result 1:", result1)

    # Nested async calls
    result2 = await process_data("https://example.com/api")
    print("Result 2:", result2)

    # Multiple awaits
    result3 = await fetch_multiple()
    print("Result 3:", result3)

    print("=== Demo Complete ===")
    return "Success"

# Run the main async function
# Note: In EL, await automatically handles event loop creation
final_result = await main()
print("Final result:", final_result)
