# Compression algorithms for EL.
# Implements Huffman coding, LZW compression, and run-length encoding.
# All implementations are pure EL with no Python dependencies.


# ============================================================================
# HUFFMAN CODING
# ============================================================================

def _huffman_node(char, freq, left, right):
    # Create a Huffman tree node
    # char: character (null for internal nodes)
    # freq: frequency/weight
    # left: left child node (or null)
    # right: right child node (or null)
    return {"char": char, "freq": freq, "left": left, "right": right}

def huffman_build_tree(frequencies):
    # Build a Huffman tree from character frequencies.
    #
    # Args:
    #   frequencies: Dict mapping characters to their frequencies
    #                Example: {"a": 5, "b": 2, "c": 1}
    #
    # Returns:
    #   Root node of the Huffman tree (dict with char/freq/left/right)
    #
    # Algorithm:
    #   1. Create leaf nodes for each character
    #   2. Repeatedly merge two lowest-frequency nodes
    #   3. Return the final root node
    #
    # Example:
    #   freq = {"a": 5, "b": 9, "c": 12, "d": 13, "e": 16, "f": 45}
    #   tree = huffman_build_tree(freq)

    if len(frequencies) == 0:
        return null

    if len(frequencies) == 1:
        # Single character - create a tree with one node
        # Get the first (and only) key by iterating
        char = null
        for c in frequencies:
            char = c
            break
        freq = frequencies[char]
        return _huffman_node(char, freq, null, null)

    # Create initial nodes (leaf nodes)
    nodes = []
    for char in frequencies:
        freq = frequencies[char]
        node = _huffman_node(char, freq, null, null)
        nodes = nodes + [node]

    # Build tree by repeatedly merging two lowest-frequency nodes
    while len(nodes) > 1:
        # Find two nodes with minimum frequency
        # Simple sort-based approach (could optimize with heap)
        min1_idx = 0
        min1_freq = nodes[0]["freq"]
        i = 1
        while i < len(nodes):
            if nodes[i]["freq"] < min1_freq:
                min1_idx = i
                min1_freq = nodes[i]["freq"]
            i = i + 1

        # Remove first minimum
        min1 = nodes[min1_idx]
        nodes = nodes[:min1_idx] + nodes[min1_idx + 1:]

        # Find second minimum
        min2_idx = 0
        min2_freq = nodes[0]["freq"]
        i = 1
        while i < len(nodes):
            if nodes[i]["freq"] < min2_freq:
                min2_idx = i
                min2_freq = nodes[i]["freq"]
            i = i + 1

        # Remove second minimum
        min2 = nodes[min2_idx]
        nodes = nodes[:min2_idx] + nodes[min2_idx + 1:]

        # Create parent node
        parent = _huffman_node(null, min1["freq"] + min2["freq"], min1, min2)
        nodes = nodes + [parent]

    return nodes[0]

def _huffman_build_codes(node, prefix, codes):
    # Recursively build Huffman codes from tree
    # node: current tree node
    # prefix: current code prefix (string of "0" and "1")
    # codes: dict to populate with char -> code mappings

    if node == null:
        return codes

    # Leaf node - assign code
    if node["left"] == null and node["right"] == null:
        if node["char"] != null:
            codes[node["char"]] = prefix if prefix != "" else "0"
        return codes

    # Internal node - recurse
    if node["left"] != null:
        codes = _huffman_build_codes(node["left"], prefix + "0", codes)
    if node["right"] != null:
        codes = _huffman_build_codes(node["right"], prefix + "1", codes)

    return codes

def huffman_encode(data, tree):
    # Encode data using a Huffman tree.
    #
    # Args:
    #   data: String to encode
    #   tree: Huffman tree (from huffman_build_tree)
    #
    # Returns:
    #   Encoded string (sequence of "0" and "1" characters)
    #
    # Example:
    #   tree = huffman_build_tree({"a": 5, "b": 2})
    #   encoded = huffman_encode("aaba", tree)
    #   # Returns something like "00010" depending on tree structure
    #
    # Raises:
    #   ValueError if data contains a character that has no code in
    #   this tree (e.g. the tree was built from different frequencies
    #   than the characters actually present in data).

    if tree == null or data == "":
        return ""

    # Build codes from tree
    codes = {}
    codes = _huffman_build_codes(tree, "", codes)

    # Encode data
    result = ""
    i = 0
    while i < len(data):
        char = data[i]
        if char in codes:
            result = result + codes[char]
        else:
            # Silently skipping would drop data and make decode()
            # produce a shorter, wrong string with no indication of
            # the loss - fail loudly instead.
            raise ValueError("character " + repr(char) + " has no Huffman code in this tree")
        i = i + 1

    return result

def huffman_decode(encoded, tree):
    # Decode Huffman-encoded data.
    #
    # Args:
    #   encoded: Encoded string (sequence of "0" and "1")
    #   tree: Huffman tree used for encoding
    #
    # Returns:
    #   Decoded original string
    #
    # Example:
    #   tree = huffman_build_tree({"a": 5, "b": 2})
    #   encoded = huffman_encode("aaba", tree)
    #   decoded = huffman_decode(encoded, tree)
    #   # Returns "aaba"

    if tree == null or encoded == "":
        return ""

    # Handle single-character tree
    if tree["left"] == null and tree["right"] == null:
        # All bits decode to the same character
        return tree["char"] * len(encoded)

    result = ""
    current = tree
    i = 0

    while i < len(encoded):
        bit = encoded[i]

        # Traverse tree
        if bit == "0":
            current = current["left"]
        else:
            current = current["right"]

        # Check if we reached a leaf
        if current["left"] == null and current["right"] == null:
            result = result + current["char"]
            current = tree  # Reset to root

        i = i + 1

    if current != tree:
        raise ValueError("encoded data ended mid-sequence (truncated or corrupt input)")

    return result


# ============================================================================
# LZW COMPRESSION
# ============================================================================

def lzw_compress(data):
    # Compress data using Lempel-Ziv-Welch algorithm.
    #
    # Args:
    #   data: String to compress
    #
    # Returns:
    #   List of integers representing compressed codes
    #
    # Algorithm:
    #   Start with dictionary of single characters (codes 0-255)
    #   As we read input, add new sequences to dictionary
    #   Output codes for longest matching sequences
    #
    # Example:
    #   compressed = lzw_compress("TOBEORNOTTOBEORTOBEORNOT")
    #   # Returns list of codes

    if data == "":
        return []

    # Initialize dictionary with single characters
    dict_size = 256
    dictionary = {}
    i = 0
    while i < 256:
        dictionary[chr(i)] = i
        i = i + 1

    result = []
    current = ""
    i = 0

    while i < len(data):
        char = data[i]
        combined = current + char

        if combined in dictionary:
            current = combined
        else:
            # Output code for current sequence
            result = result + [dictionary[current]]

            # Add new sequence to dictionary
            dictionary[combined] = dict_size
            dict_size = dict_size + 1

            # Start new sequence
            current = char

        i = i + 1

    # Output code for last sequence
    if current != "":
        result = result + [dictionary[current]]

    return result

def lzw_decompress(compressed):
    # Decompress LZW-compressed data.
    #
    # Args:
    #   compressed: List of integer codes (from lzw_compress)
    #
    # Returns:
    #   Decompressed original string
    #
    # Example:
    #   compressed = lzw_compress("TOBEORNOTTOBEORTOBEORNOT")
    #   decompressed = lzw_decompress(compressed)
    #   # Returns "TOBEORNOTTOBEORTOBEORNOT"

    if len(compressed) == 0:
        return ""

    # Initialize dictionary with single characters
    dict_size = 256
    dictionary = {}
    i = 0
    while i < 256:
        dictionary[i] = chr(i)
        i = i + 1

    # Get first code
    code = compressed[0]
    current = dictionary[code]
    result = current

    i = 1
    while i < len(compressed):
        code = compressed[i]

        # Check if code is in dictionary
        if code in dictionary:
            entry = dictionary[code]
        else:
            # Special case: code not in dictionary yet
            # This happens when pattern is like "...XX..." where X is the new code
            entry = current + current[0]

        result = result + entry

        # Add new entry to dictionary
        dictionary[dict_size] = current + entry[0]
        dict_size = dict_size + 1

        current = entry
        i = i + 1

    return result


# ============================================================================
# RUN-LENGTH ENCODING
# ============================================================================

def rle_encode(data):
    # Encode data using run-length encoding.
    #
    # Args:
    #   data: String to encode
    #
    # Returns:
    #   Encoded string in format "codepoint,count,codepoint,count,..."
    #   (the character is stored as its Unicode codepoint, not as a
    #   literal character, so a "," in the input data can never be
    #   confused with the field separator - see rle_decode)
    #
    # Example:
    #   encoded = rle_encode("aaabbbcccaaa")
    #   # Returns "97,3,98,3,99,3,97,3"
    #
    # Note:
    #   Works best for data with long runs of repeated characters.
    #   May increase size for random data.

    if data == "":
        return ""

    result = ""
    current_char = data[0]
    count = 1
    i = 1

    while i < len(data):
        if data[i] == current_char:
            count = count + 1
        else:
            # Output current run
            if result != "":
                result = result + ","
            result = result + str(ord(current_char)) + "," + str(count)

            # Start new run
            current_char = data[i]
            count = 1

        i = i + 1

    # Output last run
    if result != "":
        result = result + ","
    result = result + str(ord(current_char)) + "," + str(count)

    return result

def rle_decode(encoded):
    # Decode run-length encoded data.
    #
    # Args:
    #   encoded: Encoded string (from rle_encode)
    #
    # Returns:
    #   Decoded original string
    #
    # Example:
    #   encoded = rle_encode("aaabbbcccaaa")
    #   decoded = rle_decode(encoded)
    #   # Returns "aaabbbcccaaa"
    #
    # Note:
    #   Characters are stored as Unicode codepoints (not literal
    #   characters), so this correctly round-trips data that itself
    #   contains "," characters - rle_encode never emits an ambiguous
    #   separator because every field is purely numeric.

    if encoded == "":
        return ""

    # Split by comma
    parts = encoded.split(",")

    result = ""
    i = 0

    while i < len(parts):
        if i + 1 < len(parts):
            char = chr(int(parts[i]))
            count = int(parts[i + 1])

            # Repeat character count times
            j = 0
            while j < count:
                result = result + char
                j = j + 1

            i = i + 2
        else:
            i = i + 1

    return result


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def calculate_frequencies(data):
    # Calculate character frequencies in data.
    #
    # Args:
    #   data: String to analyze
    #
    # Returns:
    #   Dict mapping characters to their frequencies (counts)
    #
    # Example:
    #   freq = calculate_frequencies("hello")
    #   # Returns {"h": 1, "e": 1, "l": 2, "o": 1}

    frequencies = {}
    i = 0

    while i < len(data):
        char = data[i]
        if char in frequencies:
            frequencies[char] = frequencies[char] + 1
        else:
            frequencies[char] = 1
        i = i + 1

    return frequencies

def compression_ratio(original, compressed):
    # Calculate compression ratio.
    #
    # Args:
    #   original: Original data size (bytes or characters)
    #   compressed: Compressed data size
    #
    # Returns:
    #   Compression ratio as a float (original / compressed)
    #   Higher values indicate better compression
    #
    # Example:
    #   ratio = compression_ratio(1000, 250)
    #   # Returns 4.0 (4:1 compression ratio)

    if compressed == 0:
        return 0.0

    return original / compressed
