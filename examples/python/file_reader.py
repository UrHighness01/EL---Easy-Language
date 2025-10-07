"""
Simple File Reader Example

Demonstrates basic file reading operations with fs.el
"""

from el.stdlib.fs import fs


def read_and_display_file(filename: str):
    """Read and display a file with line numbers."""
    print(f"📖 Reading file: {filename}\n")

    if not fs.exists(filename):
        print(f"❌ Error: File '{filename}' not found!")
        return

    # Read file as lines
    lines = fs.read_lines(filename)

    # Display with line numbers
    print(f"File has {len(lines)} lines:\n")
    print("-" * 60)

    for i, line in enumerate(lines, 1):
        print(f"{i:4d} | {line}")

    print("-" * 60)

    # File info
    info = fs.stat(filename)
    print(f"\nFile size: {info['size']} bytes")


def count_words_in_file(filename: str):
    """Count words in a text file."""
    if not fs.exists(filename):
        print(f"❌ Error: File '{filename}' not found!")
        return

    content = fs.read(filename)

    # Simple word counting
    words = content.split()
    lines = content.split('\n')
    chars = len(content)

    print(f"📊 Statistics for {filename}:")
    print(f"  Lines: {len(lines)}")
    print(f"  Words: {len(words)}")
    print(f"  Characters: {chars}")


# Example usage
if __name__ == "__main__":
    # Create a sample file
    sample_file = "sample.txt"

    fs.write(sample_file, """This is a sample file.
It has multiple lines.
We can read it with fs.read() or fs.read_lines().
Each function is useful for different purposes.
""")

    print("Created sample file\n")

    # Read and display
    read_and_display_file(sample_file)
    print()

    # Count words
    count_words_in_file(sample_file)

    # Clean up
    fs.remove(sample_file)
    print(f"\n🗑️  Cleaned up {sample_file}")
