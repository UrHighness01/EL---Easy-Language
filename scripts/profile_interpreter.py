"""
Performance profiling script for the EL interpreter.
Identifies bottlenecks in hot code paths.
"""

import cProfile
import pstats
import io
from pathlib import Path
from el.interpreter import Interpreter
from el.parser import Parser
from el.lexer import Lexer

# Create a realistic test program
TEST_PROGRAM = """
# Comprehensive test covering common patterns
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)

def process_data(items):
    result = []
    for item in items:
        if item > 0:
            result.append(item * 2)
    return result

# List comprehension
squares = [x * x for x in range(100)]

# Dict comprehension
mapping = {str(i): i * 2 for i in range(50)}

# Nested loops
matrix = []
for i in range(20):
    row = []
    for j in range(20):
        row.append(i * j)
    matrix.append(row)

# Function calls
data = list(range(100))
processed = process_data(data)

# Recursion
fib_10 = fibonacci(10)

# Walrus operator
results = []
n = 0
while (n := n + 1) < 20:
    results.append(n * 2)

# Pattern matching
def classify(value):
    match value:
        case 0:
            return "zero"
        case 1 | 2 | 3:
            return "small"
        case _:
            return "large"

classifications = [classify(i % 5) for i in range(100)]

# More comprehensions
nested = [[i + j for j in range(10)] for i in range(10)]
filtered = [x for x in range(100) if x % 3 == 0]
"""

def profile_interpreter():
    """Profile the interpreter on a realistic workload."""
    print("=" * 80)
    print("EL Interpreter Performance Profile")
    print("=" * 80)

    # Parse the program once (not profiled - we want runtime)
    lexer = Lexer(TEST_PROGRAM)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()

    # Profile the interpreter execution
    profiler = cProfile.Profile()
    profiler.enable()

    # Run the interpreter
    interp = Interpreter()
    interp.exec(ast)

    profiler.disable()

    # Generate statistics
    s = io.StringIO()
    stats = pstats.Stats(profiler, stream=s)
    stats.strip_dirs()
    stats.sort_stats('cumulative')

    print("\n" + "=" * 80)
    print("TOP 30 FUNCTIONS BY CUMULATIVE TIME")
    print("=" * 80)
    stats.print_stats(30)

    # Sort by total time
    stats.sort_stats('tottime')
    print("\n" + "=" * 80)
    print("TOP 30 FUNCTIONS BY TOTAL TIME")
    print("=" * 80)
    stats.print_stats(30)

    # Print the output
    print(s.getvalue())

    # Save to file
    output_file = Path(__file__).parent / "profile_results.txt"
    with open(output_file, 'w') as f:
        f.write(s.getvalue())

    print(f"\n✅ Profile saved to: {output_file}")

    # Extract key insights
    print("\n" + "=" * 80)
    print("KEY INSIGHTS - Top EL Interpreter Functions")
    print("=" * 80)

    # Manually extract top functions by looking at the stats object's internal structure
    # The stats attribute exists but type hints may not know about it
    try:
        top_functions = []
        if hasattr(stats, 'stats'):
            for func, data in stats.stats.items():  # type: ignore
                filename, line, funcname = func
                if 'el/' in filename or 'interpreter.py' in filename or 'parser.py' in filename:
                    cc, nc, tt, ct, callers = data
                    top_functions.append((funcname, tt, ct, nc))

            top_functions.sort(key=lambda x: x[1], reverse=True)

            print("\nTop 10 EL functions by total time:")
            print(f"{'Function':<30} {'TotTime':<12} {'CumTime':<12} {'Calls':<10}")
            print("-" * 70)
            for funcname, tottime, cumtime, ncalls in top_functions[:10]:
                print(f"{funcname:<30} {tottime:<12.4f} {cumtime:<12.4f} {ncalls:<10}")
    except Exception as e:
        print(f"Could not extract detailed insights: {e}")

    print("\n💡 Optimization targets:")
    print("   - Functions with high total time (hot paths)")
    print("   - Functions called many times (caching opportunities)")
    print("   - Env.get() / Env.assign() overhead (scoping optimization)")

if __name__ == "__main__":
    profile_interpreter()
