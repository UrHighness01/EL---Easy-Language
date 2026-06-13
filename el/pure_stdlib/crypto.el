# Cryptographic hash functions for EL.
# Implements SHA-256, SHA-1, and MD5 hashing algorithms.
# All implementations are pure EL with no Python dependencies.
# References: FIPS 180-4 (SHA-2), RFC 1321 (MD5), FIPS 180-1 (SHA-1)


# ============================================================================
# SHA-256 IMPLEMENTATION (FIPS 180-4)
# ============================================================================

# SHA-256 Constants (first 32 bits of fractional parts of cube roots of first 64 primes)
SHA256_K = [0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]

def _rotr(n, b):
    # Rotate right: shift right and wrap around
    # (n >> b) | ((n << (32 - b)) & 0xFFFFFFFF)
    return ((n >> b) | (n << (32 - b))) & 0xFFFFFFFF

def _sha256_ch(x, y, z):
    # Ch(x,y,z) = (x & y) ^ (~x & z)
    return (x & y) ^ ((~x) & z)

def _sha256_maj(x, y, z):
    # Maj(x,y,z) = (x & y) ^ (x & z) ^ (y & z)
    return (x & y) ^ (x & z) ^ (y & z)

def _sha256_sigma0(x):
    # Σ0(x) = ROTR²(x) ^ ROTR¹³(x) ^ ROTR²²(x)
    return _rotr(x, 2) ^ _rotr(x, 13) ^ _rotr(x, 22)

def _sha256_sigma1(x):
    # Σ1(x) = ROTR⁶(x) ^ ROTR¹¹(x) ^ ROTR²⁵(x)
    return _rotr(x, 6) ^ _rotr(x, 11) ^ _rotr(x, 25)

def _sha256_gamma0(x):
    # σ0(x) = ROTR⁷(x) ^ ROTR¹⁸(x) ^ SHR³(x)
    return _rotr(x, 7) ^ _rotr(x, 18) ^ (x >> 3)

def _sha256_gamma1(x):
    # σ1(x) = ROTR¹⁷(x) ^ ROTR¹⁹(x) ^ SHR¹⁰(x)
    return _rotr(x, 17) ^ _rotr(x, 19) ^ (x >> 10)

def sha256(message):
    # Initialize hash values (first 32 bits of fractional parts of square roots of first 8 primes)
    h0 = 0x6a09e667
    h1 = 0xbb67ae85
    h2 = 0x3c6ef372
    h3 = 0xa54ff53a
    h4 = 0x510e527f
    h5 = 0x9b05688c
    h6 = 0x1f83d9ab
    h7 = 0x5be0cd19

    # Convert message to bytes
    msg_bytes = [ord(c) for c in message]

    # Pre-processing: add padding
    msg_len = len(msg_bytes)
    msg_bits = msg_len * 8

    # Append 0x80 (10000000 in binary)
    msg_bytes.append(0x80)

    # Append zeros until message length ≡ 448 (mod 512)
    while (len(msg_bytes) % 64) != 56:
        msg_bytes.append(0x00)

    # Append original message length as 64-bit big-endian
    # Since EL doesn't have 64-bit ops easily, we'll use two 32-bit values
    msg_bytes.append(0)  # High 32 bits of length (always 0 for reasonable strings)
    msg_bytes.append(0)
    msg_bytes.append(0)
    msg_bytes.append(0)
    msg_bytes.append((msg_bits >> 24) & 0xFF)
    msg_bytes.append((msg_bits >> 16) & 0xFF)
    msg_bytes.append((msg_bits >> 8) & 0xFF)
    msg_bytes.append(msg_bits & 0xFF)

    # Process message in 512-bit (64-byte) chunks
    chunk_idx = 0
    while chunk_idx < len(msg_bytes):
        chunk = msg_bytes[chunk_idx:chunk_idx + 64]

        # Create message schedule array W[0..63]
        w = []

        # First 16 words from chunk (big-endian)
        i = 0
        while i < 16:
            word = (chunk[i * 4] << 24) | (chunk[i * 4 + 1] << 16) | (chunk[i * 4 + 2] << 8) | chunk[i * 4 + 3]
            w.append(word & 0xFFFFFFFF)
            i = i + 1

        # Extend to 64 words
        i = 16
        while i < 64:
            s0 = _sha256_gamma0(w[i - 15])
            s1 = _sha256_gamma1(w[i - 2])
            word = (w[i - 16] + s0 + w[i - 7] + s1) & 0xFFFFFFFF
            w.append(word)
            i = i + 1

        # Initialize working variables
        a = h0
        b = h1
        c = h2
        d = h3
        e = h4
        f = h5
        g = h6
        h = h7

        # Main loop
        i = 0
        while i < 64:
            s1 = _sha256_sigma1(e)
            ch = _sha256_ch(e, f, g)
            temp1 = (h + s1 + ch + SHA256_K[i] + w[i]) & 0xFFFFFFFF
            s0 = _sha256_sigma0(a)
            maj = _sha256_maj(a, b, c)
            temp2 = (s0 + maj) & 0xFFFFFFFF

            h = g
            g = f
            f = e
            e = (d + temp1) & 0xFFFFFFFF
            d = c
            c = b
            b = a
            a = (temp1 + temp2) & 0xFFFFFFFF

            i = i + 1

        # Add compressed chunk to current hash value
        h0 = (h0 + a) & 0xFFFFFFFF
        h1 = (h1 + b) & 0xFFFFFFFF
        h2 = (h2 + c) & 0xFFFFFFFF
        h3 = (h3 + d) & 0xFFFFFFFF
        h4 = (h4 + e) & 0xFFFFFFFF
        h5 = (h5 + f) & 0xFFFFFFFF
        h6 = (h6 + g) & 0xFFFFFFFF
        h7 = (h7 + h) & 0xFFFFFFFF

        chunk_idx = chunk_idx + 64

    # Produce final hash value (big-endian)
    def word_to_hex(w):
        hex_chars = "0123456789abcdef"
        result = ""
        i = 0
        while i < 8:
            shift = (7 - i) * 4
            nibble = (w >> shift) & 0xF
            result = result + hex_chars[nibble]
            i = i + 1
        return result

    hash_str = word_to_hex(h0) + word_to_hex(h1) + word_to_hex(h2) + word_to_hex(h3)
    hash_str = hash_str + word_to_hex(h4) + word_to_hex(h5) + word_to_hex(h6) + word_to_hex(h7)

    return hash_str


# ============================================================================
# MD5 IMPLEMENTATION (RFC 1321)
# ============================================================================

# MD5 auxiliary functions
def _md5_f(x, y, z):
    return (x & y) | ((~x) & z)

def _md5_g(x, y, z):
    return (x & z) | (y & (~z))

def _md5_h(x, y, z):
    return x ^ y ^ z

def _md5_i(x, y, z):
    return y ^ (x | (~z))

def _rotl(n, b):
    # Rotate left
    return ((n << b) | (n >> (32 - b))) & 0xFFFFFFFF

def md5(message):
    # Initialize hash values
    a0 = 0x67452301
    b0 = 0xefcdab89
    c0 = 0x98badcfe
    d0 = 0x10325476

    # MD5 shift amounts
    s = [7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21]

    # MD5 constants (sine-based)
    k = [0xd76aa478, 0xe8c7b756, 0x242070db, 0xc1bdceee, 0xf57c0faf, 0x4787c62a, 0xa8304613, 0xfd469501, 0x698098d8, 0x8b44f7af, 0xffff5bb1, 0x895cd7be, 0x6b901122, 0xfd987193, 0xa679438e, 0x49b40821, 0xf61e2562, 0xc040b340, 0x265e5a51, 0xe9b6c7aa, 0xd62f105d, 0x02441453, 0xd8a1e681, 0xe7d3fbc8, 0x21e1cde6, 0xc33707d6, 0xf4d50d87, 0x455a14ed, 0xa9e3e905, 0xfcefa3f8, 0x676f02d9, 0x8d2a4c8a, 0xfffa3942, 0x8771f681, 0x6d9d6122, 0xfde5380c, 0xa4beea44, 0x4bdecfa9, 0xf6bb4b60, 0xbebfbc70, 0x289b7ec6, 0xeaa127fa, 0xd4ef3085, 0x04881d05, 0xd9d4d039, 0xe6db99e5, 0x1fa27cf8, 0xc4ac5665, 0xf4292244, 0x432aff97, 0xab9423a7, 0xfc93a039, 0x655b59c3, 0x8f0ccc92, 0xffeff47d, 0x85845dd1, 0x6fa87e4f, 0xfe2ce6e0, 0xa3014314, 0x4e0811a1, 0xf7537e82, 0xbd3af235, 0x2ad7d2bb, 0xeb86d391]

    # Convert message to bytes
    msg_bytes = [ord(c) for c in message]
    msg_len = len(msg_bytes)
    msg_bits = msg_len * 8

    # Padding
    msg_bytes.append(0x80)
    while (len(msg_bytes) % 64) != 56:
        msg_bytes.append(0x00)

    # Append length as 64-bit little-endian
    msg_bytes.append(msg_bits & 0xFF)
    msg_bytes.append((msg_bits >> 8) & 0xFF)
    msg_bytes.append((msg_bits >> 16) & 0xFF)
    msg_bytes.append((msg_bits >> 24) & 0xFF)
    msg_bytes.append(0)
    msg_bytes.append(0)
    msg_bytes.append(0)
    msg_bytes.append(0)

    # Process 512-bit chunks
    chunk_idx = 0
    while chunk_idx < len(msg_bytes):
        chunk = msg_bytes[chunk_idx:chunk_idx + 64]

        # Break chunk into 16 32-bit little-endian words
        m = []
        i = 0
        while i < 16:
            word = chunk[i * 4] | (chunk[i * 4 + 1] << 8) | (chunk[i * 4 + 2] << 16) | (chunk[i * 4 + 3] << 24)
            m.append(word & 0xFFFFFFFF)
            i = i + 1

        # Initialize working variables
        a = a0
        b = b0
        c = c0
        d = d0

        # Main loop
        i = 0
        while i < 64:
            if i < 16:
                f = _md5_f(b, c, d)
                g = i
            elif i < 32:
                f = _md5_g(b, c, d)
                g = (5 * i + 1) % 16
            elif i < 48:
                f = _md5_h(b, c, d)
                g = (3 * i + 5) % 16
            else:
                f = _md5_i(b, c, d)
                g = (7 * i) % 16

            f = (f + a + k[i] + m[g]) & 0xFFFFFFFF
            a = d
            d = c
            c = b
            b = (b + _rotl(f, s[i])) & 0xFFFFFFFF

            i = i + 1

        # Add this chunk's hash to result
        a0 = (a0 + a) & 0xFFFFFFFF
        b0 = (b0 + b) & 0xFFFFFFFF
        c0 = (c0 + c) & 0xFFFFFFFF
        d0 = (d0 + d) & 0xFFFFFFFF

        chunk_idx = chunk_idx + 64

    # Produce final hash (little-endian)
    def word_to_hex_le(w):
        hex_chars = "0123456789abcdef"
        result = ""
        i = 0
        while i < 4:
            byte = (w >> (i * 8)) & 0xFF
            result = result + hex_chars[(byte >> 4) & 0xF] + hex_chars[byte & 0xF]
            i = i + 1
        return result

    return word_to_hex_le(a0) + word_to_hex_le(b0) + word_to_hex_le(c0) + word_to_hex_le(d0)


# ============================================================================
# SHA-1 IMPLEMENTATION (FIPS 180-1)
# ============================================================================

def sha1(message):
    # Initialize hash values
    h0 = 0x67452301
    h1 = 0xEFCDAB89
    h2 = 0x98BADCFE
    h3 = 0x10325476
    h4 = 0xC3D2E1F0

    # Convert message to bytes
    msg_bytes = [ord(c) for c in message]
    msg_len = len(msg_bytes)
    msg_bits = msg_len * 8

    # Padding
    msg_bytes.append(0x80)
    while (len(msg_bytes) % 64) != 56:
        msg_bytes.append(0x00)

    # Append length as 64-bit big-endian
    msg_bytes.append(0)
    msg_bytes.append(0)
    msg_bytes.append(0)
    msg_bytes.append(0)
    msg_bytes.append((msg_bits >> 24) & 0xFF)
    msg_bytes.append((msg_bits >> 16) & 0xFF)
    msg_bytes.append((msg_bits >> 8) & 0xFF)
    msg_bytes.append(msg_bits & 0xFF)

    # Process 512-bit chunks
    chunk_idx = 0
    while chunk_idx < len(msg_bytes):
        chunk = msg_bytes[chunk_idx:chunk_idx + 64]

        # Break chunk into 16 32-bit big-endian words
        w = []
        i = 0
        while i < 16:
            word = (chunk[i * 4] << 24) | (chunk[i * 4 + 1] << 16) | (chunk[i * 4 + 2] << 8) | chunk[i * 4 + 3]
            w.append(word & 0xFFFFFFFF)
            i = i + 1

        # Extend to 80 words
        i = 16
        while i < 80:
            temp = w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16]
            w.append(_rotl(temp, 1))
            i = i + 1

        # Initialize working variables
        a = h0
        b = h1
        c = h2
        d = h3
        e = h4

        # Main loop
        i = 0
        while i < 80:
            if i < 20:
                f = (b & c) | ((~b) & d)
                k = 0x5A827999
            elif i < 40:
                f = b ^ c ^ d
                k = 0x6ED9EBA1
            elif i < 60:
                f = (b & c) | (b & d) | (c & d)
                k = 0x8F1BBCDC
            else:
                f = b ^ c ^ d
                k = 0xCA62C1D6

            temp = (_rotl(a, 5) + f + e + k + w[i]) & 0xFFFFFFFF
            e = d
            d = c
            c = _rotl(b, 30)
            b = a
            a = temp

            i = i + 1

        # Add this chunk's hash to result
        h0 = (h0 + a) & 0xFFFFFFFF
        h1 = (h1 + b) & 0xFFFFFFFF
        h2 = (h2 + c) & 0xFFFFFFFF
        h3 = (h3 + d) & 0xFFFFFFFF
        h4 = (h4 + e) & 0xFFFFFFFF

        chunk_idx = chunk_idx + 64

    # Produce final hash (big-endian)
    def word_to_hex(w):
        hex_chars = "0123456789abcdef"
        result = ""
        i = 0
        while i < 8:
            shift = (7 - i) * 4
            nibble = (w >> shift) & 0xF
            result = result + hex_chars[nibble]
            i = i + 1
        return result

    return word_to_hex(h0) + word_to_hex(h1) + word_to_hex(h2) + word_to_hex(h3) + word_to_hex(h4)


# ============================================================================
# HMAC IMPLEMENTATION (RFC 2104)
# ============================================================================

def _hex_to_int(hex_str):
    # Convert a hex string to an integer.
    # Helper function since EL's int() doesn't support base parameter.
    result = 0
    i = 0
    while i < len(hex_str):
        char = hex_str[i]
        if char >= "0" and char <= "9":
            digit = ord(char) - ord("0")
        elif char >= "a" and char <= "f":
            digit = ord(char) - ord("a") + 10
        elif char >= "A" and char <= "F":
            digit = ord(char) - ord("A") + 10
        else:
            digit = 0
        result = result * 16 + digit
        i = i + 1
    return result

def _xor_bytes(a, b):
    # XOR two byte lists of equal length.
    result = []
    i = 0
    while i < len(a):
        result.append(a[i] ^ b[i])
        i = i + 1
    return result

def _hmac_generic(hash_func, block_size, key, message):
    # Generic HMAC implementation for any hash function.
    # Args:
    #   hash_func: Hash function that takes a string and returns hex digest
    #   block_size: Block size of the hash function in bytes (64 for SHA-256/SHA-1/MD5)
    #   key: Key as string
    #   message: Message as string
    # Returns:
    #   Hex digest string
    # Convert key to bytes
    key_bytes = [ord(c) for c in key]

    # If key is longer than block size, hash it
    if len(key_bytes) > block_size:
        key_hash = hash_func(key)
        key_bytes = []
        i = 0
        while i < len(key_hash):
            # Convert hex pairs to bytes
            hex_pair = key_hash[i:i+2]
            byte_val = _hex_to_int(hex_pair)
            key_bytes.append(byte_val)
            i = i + 2

    # Pad key to block size
    while len(key_bytes) < block_size:
        key_bytes.append(0)

    # Create inner and outer padding
    ipad = [0x36] * block_size
    opad = [0x5C] * block_size

    # XOR key with padding
    inner_key = _xor_bytes(key_bytes, ipad)
    outer_key = _xor_bytes(key_bytes, opad)

    # Convert byte lists back to strings
    inner_key_str = ""
    i = 0
    while i < len(inner_key):
        inner_key_str = inner_key_str + chr(inner_key[i])
        i = i + 1

    outer_key_str = ""
    i = 0
    while i < len(outer_key):
        outer_key_str = outer_key_str + chr(outer_key[i])
        i = i + 1

    # Compute inner hash: H(K XOR ipad || message)
    inner_hash = hash_func(inner_key_str + message)

    # Convert inner hash hex to bytes for outer hash
    inner_hash_bytes = ""
    i = 0
    while i < len(inner_hash):
        hex_pair = inner_hash[i:i+2]
        byte_val = _hex_to_int(hex_pair)
        inner_hash_bytes = inner_hash_bytes + chr(byte_val)
        i = i + 2

    # Compute outer hash: H(K XOR opad || inner_hash)
    return hash_func(outer_key_str + inner_hash_bytes)

def hmac_sha256(key, message):
    # Compute HMAC-SHA256.
    # Args:
    #   key: Secret key as string
    #   message: Message to authenticate as string
    # Returns:
    #   64-character hex string (256 bits)
    # Example:
    #   hmac_sha256("key", "message")
    #   # "6e9ef29b75fffc5b7abae527d58fdadb2fe42e7219011976917343065f58ed4a"
    return _hmac_generic(sha256, 64, key, message)

def hmac_sha1(key, message):
    # Compute HMAC-SHA1.
    # Args:
    #   key: Secret key as string
    #   message: Message to authenticate as string
    # Returns:
    #   40-character hex string (160 bits)
    # Example:
    #   hmac_sha1("key", "message")
    #   # "2088df74d5f2146b48146caf4965377e9d0be3a4"
    return _hmac_generic(sha1, 64, key, message)

def hmac_md5(key, message):
    # Compute HMAC-MD5.
    # Args:
    #   key: Secret key as string
    #   message: Message to authenticate as string
    # Returns:
    #   32-character hex string (128 bits)
    # Example:
    #   hmac_md5("key", "message")
    #   # "80070713463e7749b90c2dc24911e275"
    # Note: HMAC-MD5 is deprecated for security applications.
    # Use HMAC-SHA256 for new applications.
    return _hmac_generic(md5, 64, key, message)


# ============================================================================
# PBKDF2 IMPLEMENTATION (RFC 2898)
# ============================================================================

def pbkdf2_hmac_sha256(password, salt, iterations, dklen):
    # Derive a key using PBKDF2-HMAC-SHA256.
    # PBKDF2 (Password-Based Key Derivation Function 2) is used to derive
    # cryptographic keys from passwords. It applies a pseudorandom function
    # (HMAC) repeatedly to provide resistance against brute-force attacks.
    # Args:
    #   password: Password as string
    #   salt: Salt as string (should be random and unique per password)
    #   iterations: Number of iterations (higher = more secure but slower)
    #              Minimum recommended: 100,000 for 2024
    #   dklen: Desired key length in bytes (e.g., 32 for 256-bit key)
    # Returns:
    #   Hex string of derived key (length = dklen * 2 hex characters)
    # Example:
    #   # Derive a 256-bit key with 100,000 iterations
    #   key = pbkdf2_hmac_sha256("password", "salt", 100000, 32)
    #   # Returns 64-character hex string (32 bytes = 256 bits)
    # Security notes:
    #   - Use a cryptographically random salt (at least 16 bytes)
    #   - Use at least 100,000 iterations (600,000+ recommended for 2024)
    #   - Store salt alongside hashed password (salt is not secret)
    #   - Never reuse salts across different passwords
    # Helper to convert hex string to byte list
    def hex_to_bytes(hex_str):
        result = []
        i = 0
        while i < len(hex_str):
            hex_pair = hex_str[i:i+2]
            byte_val = _hex_to_int(hex_pair)
            result.append(byte_val)
            i = i + 2
        return result

    # Helper to XOR two byte lists
    def xor_lists(a, b):
        result = []
        i = 0
        while i < len(a):
            result.append(a[i] ^ b[i])
            i = i + 1
        return result

    # Helper to convert byte list to hex string
    def bytes_to_hex(bytes_list):
        hex_chars = "0123456789abcdef"
        result = ""
        i = 0
        while i < len(bytes_list):
            byte_val = bytes_list[i]
            result = result + hex_chars[(byte_val >> 4) & 0xF]
            result = result + hex_chars[byte_val & 0xF]
            i = i + 1
        return result

    # PBKDF2 implementation
    hash_len = 32  # SHA-256 produces 32 bytes
    num_blocks = (dklen + hash_len - 1) // hash_len  # Ceiling division

    derived_key = []

    block_num = 1
    while block_num <= num_blocks:
        # U1 = PRF(password, salt || block_number)
        block_bytes = [0, 0, 0, block_num]
        salt_with_block = salt + chr(block_bytes[0]) + chr(block_bytes[1]) + chr(block_bytes[2]) + chr(block_bytes[3])

        u = hmac_sha256(password, salt_with_block)
        u_bytes = hex_to_bytes(u)

        # T = U1
        t = u_bytes[:]

        # For iterations 2 to c: U_i = PRF(password, U_{i-1}), T = T XOR U_i
        iteration = 2
        while iteration <= iterations:
            # Convert u_bytes to string for HMAC input
            u_str = ""
            i = 0
            while i < len(u_bytes):
                u_str = u_str + chr(u_bytes[i])
                i = i + 1

            u = hmac_sha256(password, u_str)
            u_bytes = hex_to_bytes(u)
            t = xor_lists(t, u_bytes)

            iteration = iteration + 1

        # Append this block to derived key
        i = 0
        while i < len(t):
            derived_key.append(t[i])
            i = i + 1

        block_num = block_num + 1

    # Truncate to desired length
    truncated = derived_key[:dklen]

    return bytes_to_hex(truncated)


# ============================================================================
# TIMING-SAFE COMPARISON (constant-time)
# ============================================================================

def compare_digest(a, b):
    # Compare two strings in constant time to prevent timing attacks.
    # This function compares two strings character by character and always
    # examines every character, regardless of when a mismatch is found.
    # This prevents timing attacks where an attacker could determine the
    # correct value by measuring how long the comparison takes.
    # Args:
    #   a: First string
    #   b: Second string
    # Returns:
    #   True if strings are equal, False otherwise
    # Example:
    #   # Safe password hash comparison
    #   stored_hash = "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8"
    #   provided_hash = sha256(user_password)
    #   if compare_digest(stored_hash, provided_hash):
    #       print("Password correct!")
    # Security note:
    #   Always use this function when comparing:
    #   - Password hashes
    #   - HMAC values
    #   - Any security-sensitive strings
    #   Never use == or != for security comparisons as they may leak
    #   timing information.
    # If lengths differ, result is false, but still check all characters
    result = len(a) == len(b)

    # Always compare the same number of characters to avoid timing leaks
    # Use the longer length to ensure we always do the same amount of work
    max_len = len(a) if len(a) > len(b) else len(b)

    i = 0
    while i < max_len:
        # Get characters (use null byte if past end of string)
        char_a = a[i] if i < len(a) else "\0"
        char_b = b[i] if i < len(b) else "\0"

        # Compare in constant time using XOR (0 if equal, non-zero if different)
        diff = ord(char_a) ^ ord(char_b)

        # Accumulate differences without short-circuiting
        if diff != 0:
            result = false

        i = i + 1

    return result
