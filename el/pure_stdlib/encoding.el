# Encoding/decoding utilities for EL.
# Provides Base64, Base32, URL encoding, and hex encoding/decoding.
# All implementations are pure EL with no Python dependencies.
# References: RFC 4648 (Base64/Base32), RFC 3986 (URL encoding)


# ============================================================================
# BASE64 ENCODING (RFC 4648)
# ============================================================================

BASE64_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
BASE64_PAD = "="


def base64_encode(input_text):
    if input_text == "":
        return ""

    # Encode to real UTF-8 bytes first - using ord(c) directly treated
    # each Unicode codepoint as a single byte, which is wrong for any
    # non-ASCII character (e.g. "ï" is 2 UTF-8 bytes, "日" is 3).
    bytes_list = list(input_text.encode("utf-8"))
    result = []

    # Process 3 bytes at a time
    i = 0
    while i < len(bytes_list):
        b1 = bytes_list[i]
        b2 = bytes_list[i + 1] if i + 1 < len(bytes_list) else 0
        b3 = bytes_list[i + 2] if i + 2 < len(bytes_list) else 0

        # Convert 3 bytes (24 bits) to 4 Base64 characters (4 * 6 bits)
        result.append(BASE64_ALPHABET[(b1 >> 2) & 0x3F])
        result.append(BASE64_ALPHABET[((b1 & 0x03) << 4) | ((b2 >> 4) & 0x0F)])
        if i + 1 < len(bytes_list):
            result.append(BASE64_ALPHABET[((b2 & 0x0F) << 2) | ((b3 >> 6) & 0x03)])
        else:
            result.append(BASE64_PAD)
        if i + 2 < len(bytes_list):
            result.append(BASE64_ALPHABET[b3 & 0x3F])
        else:
            result.append(BASE64_PAD)

        i = i + 3

    return "".join(result)


def base64_decode(encoded):
    if encoded == "":
        return ""

    # Build reverse lookup table
    decode_table = {}
    i = 0
    while i < len(BASE64_ALPHABET):
        decode_table[BASE64_ALPHABET[i]] = i
        i = i + 1

    # Remove padding and process
    clean = encoded.replace(BASE64_PAD, "")
    bytes_list = []

    i = 0
    while i < len(clean):
        # Get 4 characters (or remaining)
        c1 = decode_table[clean[i]] if i < len(clean) else 0
        c2 = decode_table[clean[i + 1]] if i + 1 < len(clean) else 0
        c3 = decode_table[clean[i + 2]] if i + 2 < len(clean) else 0
        c4 = decode_table[clean[i + 3]] if i + 3 < len(clean) else 0

        # Convert 4 Base64 chars back to 3 bytes
        b1 = (c1 << 2) | ((c2 >> 4) & 0x03)
        bytes_list.append(b1)

        if i + 2 < len(clean):
            b2 = ((c2 & 0x0F) << 4) | ((c3 >> 2) & 0x0F)
            bytes_list.append(b2)

        if i + 3 < len(clean):
            b3 = ((c3 & 0x03) << 6) | c4
            bytes_list.append(b3)

        i = i + 4

    return bytes(bytes_list).decode("utf-8")


# ============================================================================
# BASE32 ENCODING (RFC 4648)
# ============================================================================

BASE32_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
BASE32_PAD = "="


def base32_encode(input_text):
    if input_text == "":
        return ""

    bytes_list = list(input_text.encode("utf-8"))
    result = []

    # Process 5 bytes at a time (40 bits → 8 Base32 chars)
    i = 0
    while i < len(bytes_list):
        b1 = bytes_list[i] if i < len(bytes_list) else 0
        b2 = bytes_list[i + 1] if i + 1 < len(bytes_list) else 0
        b3 = bytes_list[i + 2] if i + 2 < len(bytes_list) else 0
        b4 = bytes_list[i + 3] if i + 3 < len(bytes_list) else 0
        b5 = bytes_list[i + 4] if i + 4 < len(bytes_list) else 0

        # Convert 5 bytes (40 bits) to 8 Base32 characters (8 * 5 bits)
        result.append(BASE32_ALPHABET[(b1 >> 3) & 0x1F])
        result.append(BASE32_ALPHABET[((b1 & 0x07) << 2) | ((b2 >> 6) & 0x03)])

        if i + 1 < len(bytes_list):
            result.append(BASE32_ALPHABET[(b2 >> 1) & 0x1F])
            result.append(BASE32_ALPHABET[((b2 & 0x01) << 4) | ((b3 >> 4) & 0x0F)])
        else:
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            i = i + 5
            continue

        if i + 2 < len(bytes_list):
            result.append(BASE32_ALPHABET[((b3 & 0x0F) << 1) | ((b4 >> 7) & 0x01)])
        else:
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            i = i + 5
            continue

        if i + 3 < len(bytes_list):
            result.append(BASE32_ALPHABET[(b4 >> 2) & 0x1F])
            result.append(BASE32_ALPHABET[((b4 & 0x03) << 3) | ((b5 >> 5) & 0x07)])
        else:
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            result.append(BASE32_PAD)
            i = i + 5
            continue

        if i + 4 < len(bytes_list):
            result.append(BASE32_ALPHABET[b5 & 0x1F])
        else:
            result.append(BASE32_PAD)

        i = i + 5

    return "".join(result)


def base32_decode(encoded):
    if encoded == "":
        return ""

    # Build reverse lookup table
    decode_table = {}
    i = 0
    while i < len(BASE32_ALPHABET):
        decode_table[BASE32_ALPHABET[i]] = i
        # Also support lowercase
        decode_table[BASE32_ALPHABET[i].lower()] = i
        i = i + 1

    # Remove padding
    clean = encoded.replace(BASE32_PAD, "")
    bytes_list = []

    i = 0
    while i < len(clean):
        # Get up to 8 characters
        c1 = decode_table[clean[i]] if i < len(clean) else 0
        c2 = decode_table[clean[i + 1]] if i + 1 < len(clean) else 0
        c3 = decode_table[clean[i + 2]] if i + 2 < len(clean) else 0
        c4 = decode_table[clean[i + 3]] if i + 3 < len(clean) else 0
        c5 = decode_table[clean[i + 4]] if i + 4 < len(clean) else 0
        c6 = decode_table[clean[i + 5]] if i + 5 < len(clean) else 0
        c7 = decode_table[clean[i + 6]] if i + 6 < len(clean) else 0
        c8 = decode_table[clean[i + 7]] if i + 7 < len(clean) else 0

        # Convert 8 Base32 chars back to 5 bytes
        b1 = (c1 << 3) | ((c2 >> 2) & 0x07)
        bytes_list.append(b1)

        if i + 2 < len(clean):
            b2 = ((c2 & 0x03) << 6) | (c3 << 1) | ((c4 >> 4) & 0x01)
            bytes_list.append(b2)

        if i + 4 < len(clean):
            b3 = ((c4 & 0x0F) << 4) | ((c5 >> 1) & 0x0F)
            bytes_list.append(b3)

        if i + 5 < len(clean):
            b4 = ((c5 & 0x01) << 7) | (c6 << 2) | ((c7 >> 3) & 0x03)
            bytes_list.append(b4)

        if i + 7 < len(clean):
            b5 = ((c7 & 0x07) << 5) | c8
            bytes_list.append(b5)

        i = i + 8

    return bytes(bytes_list).decode("utf-8")


# ============================================================================
# URL ENCODING (RFC 3986 - Percent Encoding)
# ============================================================================

URL_SAFE_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~"


def _byte_to_hex(byte_val):
    hex_chars = "0123456789ABCDEF"
    high = (byte_val >> 4) & 0x0F
    low = byte_val & 0x0F
    return hex_chars[high] + hex_chars[low]


def _hex_to_byte(hex_str):
    hex_chars = "0123456789ABCDEFabcdef"

    high_char = hex_str[0]
    low_char = hex_str[1]

    high_val = 0
    low_val = 0

    i = 0
    while i < len(hex_chars):
        if hex_chars[i] == high_char:
            high_val = i % 16
        if hex_chars[i] == low_char:
            low_val = i % 16
        i = i + 1

    return (high_val << 4) | low_val


def url_encode(input_text):
    # Percent-encode on UTF-8 bytes, not Unicode codepoints directly - a
    # non-ASCII character is more than one UTF-8 byte (e.g. "ï" is 2
    # bytes, "日" is 3), so %XX-encoding ord(char) straight produces
    # invalid, non-roundtripping output for any non-ASCII text.
    result = []
    i = 0
    while i < len(input_text):
        char = input_text[i]
        # Check if character is safe
        safe = 0
        j = 0
        while j < len(URL_SAFE_CHARS):
            if char == URL_SAFE_CHARS[j]:
                safe = 1
            j = j + 1

        if safe == 1:
            result.append(char)
        else:
            encoded_bytes = char.encode("utf-8")
            k = 0
            while k < len(encoded_bytes):
                hex_str = _byte_to_hex(encoded_bytes[k])
                result.append("%" + hex_str)
                k = k + 1

        i = i + 1

    return "".join(result)


def url_decode(encoded):
    byte_values = []
    i = 0
    while i < len(encoded):
        char = encoded[i]
        if char == "%":
            # Decode %XX sequence
            if i + 2 < len(encoded):
                hex_str = encoded[i + 1] + encoded[i + 2]
                byte_values.append(_hex_to_byte(hex_str))
                i = i + 3
            else:
                # Malformed encoding, just append %
                byte_values.append(ord(char))
                i = i + 1
        else:
            encoded_char_bytes = char.encode("utf-8")
            k = 0
            while k < len(encoded_char_bytes):
                byte_values.append(encoded_char_bytes[k])
                k = k + 1
            i = i + 1

    return bytes(byte_values).decode("utf-8")


# ============================================================================
# HEX ENCODING
# ============================================================================

def hex_encode(input_text):
    if input_text == "":
        return ""

    hex_chars = "0123456789abcdef"
    result = []

    bytes_list = list(input_text.encode("utf-8"))
    i = 0
    while i < len(bytes_list):
        byte_val = bytes_list[i]
        high = (byte_val >> 4) & 0x0F
        low = byte_val & 0x0F
        result.append(hex_chars[high] + hex_chars[low])
        i = i + 1

    return "".join(result)


def hex_decode(hex_str):
    if hex_str == "":
        return ""

    # Odd-length input has no valid byte for its trailing nibble (real
    # Python's bytes.fromhex raises ValueError here) - the old `i + 1 <
    # len(hex_str)` loop condition instead silently stopped one char
    # short and dropped the final character with no error at all.
    if len(hex_str) % 2 != 0:
        raise ValueError("non-hexadecimal number of digits")

    # Build lookup table
    hex_digits = "0123456789abcdef"
    decode_table = {}
    i = 0
    while i < 16:
        decode_table[hex_digits[i]] = i
        decode_table[hex_digits[i].upper()] = i
        i = i + 1

    byte_values = []
    i = 0
    while i + 1 < len(hex_str):
        high_val = decode_table[hex_str[i]]
        low_val = decode_table[hex_str[i + 1]]
        byte_val = (high_val << 4) | low_val
        byte_values.append(byte_val)
        i = i + 2

    return bytes(byte_values).decode("utf-8")

