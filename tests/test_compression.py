"""Tests for compression module (Huffman, LZW, RLE)."""
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run_code(code):
    """Helper to run EL code and return environment."""
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()

    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ============================================================================
# HUFFMAN CODING TESTS
# ============================================================================

def test_huffman_simple():
    """Test basic Huffman encoding/decoding."""
    code = """
import compression

# Simple frequencies
freq = {"a": 5, "b": 2}
tree = compression.huffman_build_tree(freq)

# Encode
data = "aaba"
encoded = compression.huffman_encode(data, tree)

# Decode
decoded = compression.huffman_decode(encoded, tree)
"""
    env = run_code(code)
    assert env["tree"] is not None
    assert env["encoded"] != ""
    assert env["decoded"] == "aaba"


def test_huffman_all_same():
    """Test Huffman with all same character."""
    code = """
import compression

freq = {"a": 10}
tree = compression.huffman_build_tree(freq)

data = "aaaa"
encoded = compression.huffman_encode(data, tree)
decoded = compression.huffman_decode(encoded, tree)
"""
    env = run_code(code)
    assert env["decoded"] == "aaaa"


def test_huffman_complex():
    """Test Huffman with multiple characters."""
    code = """
import compression

# Calculate frequencies
data = "this is an example of huffman encoding"
freq = compression.calculate_frequencies(data)

# Build tree and encode
tree = compression.huffman_build_tree(freq)
encoded = compression.huffman_encode(data, tree)
decoded = compression.huffman_decode(encoded, tree)
"""
    env = run_code(code)
    assert env["decoded"] == "this is an example of huffman encoding"


def test_huffman_empty():
    """Test Huffman with empty input."""
    code = """
import compression

freq = {}
tree = compression.huffman_build_tree(freq)

data = ""
encoded = compression.huffman_encode(data, tree)
decoded = compression.huffman_decode(encoded, tree)
"""
    env = run_code(code)
    assert env["tree"] is None
    assert env["encoded"] == ""
    assert env["decoded"] == ""


def test_huffman_special_chars():
    """Test Huffman with special characters."""
    code = """
import compression

data = "hello, world! 123"
freq = compression.calculate_frequencies(data)
tree = compression.huffman_build_tree(freq)

encoded = compression.huffman_encode(data, tree)
decoded = compression.huffman_decode(encoded, tree)
"""
    env = run_code(code)
    assert env["decoded"] == "hello, world! 123"


def test_huffman_repeated_pattern():
    """Test Huffman with repeated patterns."""
    code = """
import compression

data = "abcabcabcabc"
freq = compression.calculate_frequencies(data)
tree = compression.huffman_build_tree(freq)

encoded = compression.huffman_encode(data, tree)
decoded = compression.huffman_decode(encoded, tree)
"""
    env = run_code(code)
    assert env["decoded"] == "abcabcabcabc"


# ============================================================================
# LZW COMPRESSION TESTS
# ============================================================================

def test_lzw_simple():
    """Test basic LZW compression/decompression."""
    code = """
import compression

data = "ababab"
compressed = compression.lzw_compress(data)
decompressed = compression.lzw_decompress(compressed)
"""
    env = run_code(code)
    assert env["decompressed"] == "ababab"
    # LZW should compress repeated patterns
    assert len(env["compressed"]) < len("ababab")


def test_lzw_classic_example():
    """Test LZW with classic example."""
    code = """
import compression

data = "TOBEORNOTTOBEORTOBEORNOT"
compressed = compression.lzw_compress(data)
decompressed = compression.lzw_decompress(compressed)
"""
    env = run_code(code)
    assert env["decompressed"] == "TOBEORNOTTOBEORTOBEORNOT"


def test_lzw_empty():
    """Test LZW with empty input."""
    code = """
import compression

data = ""
compressed = compression.lzw_compress(data)
decompressed = compression.lzw_decompress(compressed)
"""
    env = run_code(code)
    assert env["compressed"] == []
    assert env["decompressed"] == ""


def test_lzw_single_char():
    """Test LZW with single character."""
    code = """
import compression

data = "a"
compressed = compression.lzw_compress(data)
decompressed = compression.lzw_decompress(compressed)
"""
    env = run_code(code)
    assert env["decompressed"] == "a"


def test_lzw_repeated_chars():
    """Test LZW with repeated characters."""
    code = """
import compression

data = "aaaaaabbbbbbcccccc"
compressed = compression.lzw_compress(data)
decompressed = compression.lzw_decompress(compressed)
"""
    env = run_code(code)
    assert env["decompressed"] == "aaaaaabbbbbbcccccc"


def test_lzw_no_repetition():
    """Test LZW with no repetition."""
    code = """
import compression

data = "abcdefg"
compressed = compression.lzw_compress(data)
decompressed = compression.lzw_decompress(compressed)
"""
    env = run_code(code)
    assert env["decompressed"] == "abcdefg"


def test_lzw_special_case():
    """Test LZW special case where code not in dictionary yet."""
    code = """
import compression

# This pattern triggers the special case in decompression
data = "ABABABA"
compressed = compression.lzw_compress(data)
decompressed = compression.lzw_decompress(compressed)
"""
    env = run_code(code)
    assert env["decompressed"] == "ABABABA"


# ============================================================================
# RUN-LENGTH ENCODING TESTS
# ============================================================================

def test_rle_simple():
    """Test basic RLE encoding/decoding."""
    code = """
import compression

data = "aaabbbccc"
encoded = compression.rle_encode(data)
decoded = compression.rle_decode(encoded)
"""
    env = run_code(code)
    assert env["encoded"] == "97,3,98,3,99,3"
    assert env["decoded"] == "aaabbbccc"


def test_rle_single_char():
    """Test RLE with single character runs."""
    code = """
import compression

data = "abc"
encoded = compression.rle_encode(data)
decoded = compression.rle_decode(encoded)
"""
    env = run_code(code)
    assert env["encoded"] == "97,1,98,1,99,1"
    assert env["decoded"] == "abc"


def test_rle_long_run():
    """Test RLE with long run."""
    code = """
import compression

data = "aaaaaaaaaaabbbb"
encoded = compression.rle_encode(data)
decoded = compression.rle_decode(encoded)
"""
    env = run_code(code)
    assert env["encoded"] == "97,11,98,4"
    assert env["decoded"] == "aaaaaaaaaaabbbb"


def test_rle_empty():
    """Test RLE with empty input."""
    code = """
import compression

data = ""
encoded = compression.rle_encode(data)
decoded = compression.rle_decode(encoded)
"""
    env = run_code(code)
    assert env["encoded"] == ""
    assert env["decoded"] == ""


def test_rle_alternating():
    """Test RLE with alternating characters (worst case)."""
    code = """
import compression

data = "ababab"
encoded = compression.rle_encode(data)
decoded = compression.rle_decode(encoded)
"""
    env = run_code(code)
    # RLE performs poorly on alternating data
    assert env["decoded"] == "ababab"
    # Encoded should be longer than original
    assert len(env["encoded"]) > len("ababab")


def test_rle_mixed_runs():
    """Test RLE with mixed run lengths."""
    code = """
import compression

data = "aaabbbcccaaa"
encoded = compression.rle_encode(data)
decoded = compression.rle_decode(encoded)
"""
    env = run_code(code)
    assert env["encoded"] == "97,3,98,3,99,3,97,3"
    assert env["decoded"] == "aaabbbcccaaa"


def test_rle_spaces():
    """Test RLE with spaces."""
    code = """
import compression

data = "aaa   bbb"
encoded = compression.rle_encode(data)
decoded = compression.rle_decode(encoded)
"""
    env = run_code(code)
    assert env["decoded"] == "aaa   bbb"


# ============================================================================
# UTILITY FUNCTION TESTS
# ============================================================================

def test_calculate_frequencies():
    """Test frequency calculation."""
    code = """
import compression

data = "hello"
freq = compression.calculate_frequencies(data)
"""
    env = run_code(code)
    freq = env["freq"]
    assert freq["h"] == 1
    assert freq["e"] == 1
    assert freq["l"] == 2
    assert freq["o"] == 1


def test_calculate_frequencies_empty():
    """Test frequency calculation with empty string."""
    code = """
import compression

data = ""
freq = compression.calculate_frequencies(data)
"""
    env = run_code(code)
    assert env["freq"] == {}


def test_compression_ratio():
    """Test compression ratio calculation."""
    code = """
import compression

# 4:1 compression ratio
ratio1 = compression.compression_ratio(1000, 250)

# 2:1 compression ratio
ratio2 = compression.compression_ratio(500, 250)

# No compression
ratio3 = compression.compression_ratio(100, 100)

# Zero compressed size
ratio4 = compression.compression_ratio(100, 0)
"""
    env = run_code(code)
    assert env["ratio1"] == 4.0
    assert env["ratio2"] == 2.0
    assert env["ratio3"] == 1.0
    assert env["ratio4"] == 0.0


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

def test_huffman_vs_rle():
    """Test Huffman vs RLE on same data."""
    code = """
import compression

# Data with long runs (good for RLE)
data = "aaaaaabbbbbbcccccc"

# RLE
rle_encoded = compression.rle_encode(data)

# Huffman
freq = compression.calculate_frequencies(data)
tree = compression.huffman_build_tree(freq)
huffman_encoded = compression.huffman_encode(data, tree)

# Both should decode correctly
rle_decoded = compression.rle_decode(rle_encoded)
huffman_decoded = compression.huffman_decode(huffman_encoded, tree)
"""
    env = run_code(code)
    assert env["rle_decoded"] == "aaaaaabbbbbbcccccc"
    assert env["huffman_decoded"] == "aaaaaabbbbbbcccccc"


def test_lzw_vs_huffman():
    """Test LZW vs Huffman on repeated patterns."""
    code = """
import compression

# Data with repeated patterns (good for LZW)
data = "abcabcabcabc"

# LZW
lzw_compressed = compression.lzw_compress(data)
lzw_decompressed = compression.lzw_decompress(lzw_compressed)

# Huffman
freq = compression.calculate_frequencies(data)
tree = compression.huffman_build_tree(freq)
huffman_encoded = compression.huffman_encode(data, tree)
huffman_decoded = compression.huffman_decode(huffman_encoded, tree)
"""
    env = run_code(code)
    assert env["lzw_decompressed"] == "abcabcabcabc"
    assert env["huffman_decoded"] == "abcabcabcabc"


def test_all_three_algorithms():
    """Test all three algorithms on same data."""
    code = """
import compression

data = "hello world hello world"

# Huffman
freq = compression.calculate_frequencies(data)
tree = compression.huffman_build_tree(freq)
huffman_encoded = compression.huffman_encode(data, tree)
huffman_decoded = compression.huffman_decode(huffman_encoded, tree)

# LZW
lzw_compressed = compression.lzw_compress(data)
lzw_decompressed = compression.lzw_decompress(lzw_compressed)

# RLE
rle_encoded = compression.rle_encode(data)
rle_decoded = compression.rle_decode(rle_encoded)

# All should produce original data
huffman_ok = huffman_decoded == data
lzw_ok = lzw_decompressed == data
rle_ok = rle_decoded == data
all_match = huffman_ok and lzw_ok and rle_ok
"""
    env = run_code(code)
    assert env["all_match"] is True


def test_huffman_decode_truncated_input_raises():
    """huffman_decode() must raise on truncated/corrupt encoded data instead
    of silently returning a partial, corrupted result."""
    code = """
import compression

freq = {"a": 10, "b": 3, "c": 1}
tree = compression.huffman_build_tree(freq)
data = "aaaaaaaaaabbbc"
encoded = compression.huffman_encode(data, tree)
truncated = encoded[0:len(encoded) - 1]
decoded = compression.huffman_decode(truncated, tree)
"""
    with pytest.raises(Exception):
        run_code(code)


def test_compress_decompress_workflow():
    """Test complete compression workflow."""
    code = """
import compression

# Original data
original = "The quick brown fox jumps over the lazy dog. The quick brown fox!"

# Calculate size
original_size = len(original)

# Try Huffman
freq = compression.calculate_frequencies(original)
tree = compression.huffman_build_tree(freq)
huffman_encoded = compression.huffman_encode(original, tree)
huffman_size = len(huffman_encoded)
huffman_decoded = compression.huffman_decode(huffman_encoded, tree)

# Try LZW
lzw_compressed = compression.lzw_compress(original)
lzw_size = len(lzw_compressed)
lzw_decompressed = compression.lzw_decompress(lzw_compressed)

# Verify correctness
huffman_ok = huffman_decoded == original
lzw_ok = lzw_decompressed == original
both_correct = huffman_ok and lzw_ok
"""
    env = run_code(code)
    assert env["both_correct"] is True
    # LZW should produce smaller output (codes vs bits)
    assert env["lzw_size"] < env["original_size"]
