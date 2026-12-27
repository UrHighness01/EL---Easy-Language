# Binary data packing/unpacking (struct module).
# Implements pack/unpack for converting between Python values and binary strings.
# All implementations are pure EL with no Python dependencies.
# Reference: Python struct module, C struct layout


# ============================================================================
# FORMAT PARSING
# ============================================================================

def _parse_format(fmt):
    # Parse a format string into (byte_order, format_chars)
    # Format: [byte_order]<type><type>...
    # Byte orders: @ (native), = (native), < (little), > (big), ! (network/big)
    # Types: b/B (byte), h/H (short), i/I (int), f (float), d (double), s (string), x (pad)

    if fmt == "":
        return ("@", [])

    first_char = fmt[0]

    # Check for byte order prefix
    if first_char in "@=<>!":
        byte_order = first_char
        format_chars = []
        i = 1
        while i < len(fmt):
            format_chars = format_chars + [fmt[i]]
            i = i + 1
        return (byte_order, format_chars)
    else:
        # Default to native byte order
        byte_order = "@"
        format_chars = []
        i = 0
        while i < len(fmt):
            format_chars = format_chars + [fmt[i]]
            i = i + 1
        return (byte_order, format_chars)

def _get_type_size(type_char):
    # Return size in bytes for each type
    if type_char == "b" or type_char == "B" or type_char == "x" or type_char == "?":
        return 1  # byte (signed/unsigned/pad/bool)
    if type_char == "h" or type_char == "H":
        return 2  # short
    if type_char == "i" or type_char == "I" or type_char == "l" or type_char == "L":
        return 4  # int/long
    if type_char == "f":
        return 4  # float
    if type_char == "d":
        return 8  # double
    if type_char == "q" or type_char == "Q":
        return 8  # long long
    # 's' requires count prefix, handled separately
    return 1

def calcsize(fmt):
    # Calculate size of binary data for format string.
    #
    # Args:
    #   fmt: Format string (e.g., "!HI" for network byte order, short + int)
    #
    # Returns:
    #   Size in bytes
    #
    # Example:
    #   size = calcsize("!HI")  # Returns 6 (2 + 4 bytes)

    parsed = _parse_format(fmt)
    byte_order = parsed[0]
    format_chars = parsed[1]

    total_size = 0
    i = 0

    while i < len(format_chars):
        char = format_chars[i]

        # Check for count prefix (e.g., "4s" for 4-byte string)
        if char >= "0" and char <= "9":
            count_str = ""
            while i < len(format_chars) and format_chars[i] >= "0" and format_chars[i] <= "9":
                count_str = count_str + format_chars[i]
                i = i + 1

            if i < len(format_chars):
                count = int(count_str)
                type_char = format_chars[i]

                if type_char == "s" or type_char == "x":
                    total_size = total_size + count
                else:
                    # Repeat type count times
                    total_size = total_size + (count * _get_type_size(type_char))
        else:
            total_size = total_size + _get_type_size(char)

        i = i + 1

    return total_size


# ============================================================================
# INTEGER PACKING/UNPACKING
# ============================================================================

def _pack_byte(value, signed):
    # Pack a byte (1 byte)
    if signed:
        # Signed byte: -128 to 127
        if value < -128 or value > 127:
            value = value % 256
            if value > 127:
                value = value - 256
        if value < 0:
            value = value + 256
    else:
        # Unsigned byte: 0 to 255
        value = value % 256

    return chr(value)

def _unpack_byte(data, offset, signed):
    # Unpack a byte
    byte_val = ord(data[offset])

    if signed and byte_val >= 128:
        return byte_val - 256
    return byte_val

def _pack_short(value, byte_order, signed):
    # Pack a short (2 bytes)
    if signed:
        # Signed short: -32768 to 32767
        if value < -32768 or value > 32767:
            value = value % 65536
            if value > 32767:
                value = value - 65536
        if value < 0:
            value = value + 65536
    else:
        # Unsigned short: 0 to 65535
        value = value % 65536

    # Split into bytes
    if byte_order == "<":
        # Little endian (LSB first)
        byte1 = value % 256
        byte2 = (value // 256) % 256
    else:
        # Big endian (MSB first) - includes "!", ">", "@", "="
        byte2 = value % 256
        byte1 = (value // 256) % 256

    return chr(byte1) + chr(byte2)

def _unpack_short(data, offset, byte_order, signed):
    # Unpack a short
    byte1 = ord(data[offset])
    byte2 = ord(data[offset + 1])

    if byte_order == "<":
        # Little endian
        value = byte1 + (byte2 * 256)
    else:
        # Big endian
        value = byte2 + (byte1 * 256)

    if signed and value >= 32768:
        return value - 65536
    return value

def _pack_int(value, byte_order, signed):
    # Pack an int (4 bytes)
    if signed:
        # Signed int: -2147483648 to 2147483647
        if value < 0:
            value = value + 4294967296
        value = value % 4294967296
    else:
        # Unsigned int: 0 to 4294967295
        value = value % 4294967296

    # Split into bytes
    if byte_order == "<":
        # Little endian
        byte1 = value % 256
        byte2 = (value // 256) % 256
        byte3 = (value // 65536) % 256
        byte4 = (value // 16777216) % 256
    else:
        # Big endian
        byte4 = value % 256
        byte3 = (value // 256) % 256
        byte2 = (value // 65536) % 256
        byte1 = (value // 16777216) % 256

    return chr(byte1) + chr(byte2) + chr(byte3) + chr(byte4)

def _unpack_int(data, offset, byte_order, signed):
    # Unpack an int
    byte1 = ord(data[offset])
    byte2 = ord(data[offset + 1])
    byte3 = ord(data[offset + 2])
    byte4 = ord(data[offset + 3])

    if byte_order == "<":
        # Little endian
        value = byte1 + (byte2 * 256) + (byte3 * 65536) + (byte4 * 16777216)
    else:
        # Big endian
        value = byte4 + (byte3 * 256) + (byte2 * 65536) + (byte1 * 16777216)

    if signed and value >= 2147483648:
        return value - 4294967296
    return value

def _pack_longlong(value, byte_order, signed):
    # Pack a long long (8 bytes) - same byte-splitting idea as
    # _pack_int, just generalized to an arbitrary number of bytes since
    # the shift amounts for 8 bytes are awkward to hand-write per-byte
    # the way the 4-byte version above does.
    num_bytes = 8
    modulus = 1 << (num_bytes * 8)
    if signed:
        if value < 0:
            value = value + modulus
        value = value % modulus
    else:
        value = value % modulus

    bytes_list = []
    i = 0
    while i < num_bytes:
        bytes_list = append(bytes_list, (value >> (i * 8)) & 255)
        i = i + 1
    # bytes_list is little-endian order (least significant byte first)
    if byte_order == "<":
        ordered = bytes_list
    else:
        ordered = bytes_list[::-1]

    result = ""
    i = 0
    while i < num_bytes:
        result = result + chr(ordered[i])
        i = i + 1
    return result

def _unpack_longlong(data, offset, byte_order, signed):
    num_bytes = 8
    modulus = 1 << (num_bytes * 8)
    value = 0
    i = 0
    while i < num_bytes:
        if byte_order == "<":
            byte_val = ord(data[offset + i])
            shift = i * 8
        else:
            byte_val = ord(data[offset + i])
            shift = (num_bytes - 1 - i) * 8
        value = value | (byte_val << shift)
        i = i + 1

    if signed and value >= (modulus // 2):
        return value - modulus
    return value


# ============================================================================
# FLOAT PACKING/UNPACKING (IEEE 754)
# ============================================================================

def _float_bits_to_bytes(bits, num_bytes, byte_order):
    out = []
    i = 0
    while i < num_bytes:
        shift = (num_bytes - 1 - i) * 8
        out = append(out, chr((bits >> shift) & 255))
        i = i + 1
    if byte_order == "<":
        # reversed() returns a lazy iterator (no len()/indexing) in
        # real Python too - this code needs an actual reversed list,
        # so slice-reverse it instead of calling the builtin.
        out = out[::-1]
    result = ""
    i = 0
    while i < len(out):
        result = result + out[i]
        i = i + 1
    return result

def _bytes_to_int(data, offset, num_bytes, byte_order):
    value = 0
    i = 0
    while i < num_bytes:
        idx = offset + (num_bytes - 1 - i if byte_order == "<" else i)
        value = (value << 8) | ord(data[idx])
        i = i + 1
    return value

def _pack_ieee754(value, byte_order, exp_bits, mantissa_bits_count, total_bytes):
    # Generic IEEE 754 packer (used for both single and double precision):
    # builds the full sign+exponent+mantissa integer with bitwise ops on a
    # single combined integer, then slices it into bytes -- far less error
    # -prone than splitting across byte boundaries by hand with //and %,
    # which previously had a real bit-layout bug for the double case (the
    # 11-bit exponent doesn't split on a byte boundary the way the 8-bit
    # single-precision exponent does).
    bias = (1 << (exp_bits - 1)) - 1
    mantissa_scale = 1 << mantissa_bits_count

    if value == 0.0:
        sign = 1 if _is_negative_zero(value) else 0
        return _float_bits_to_bytes(sign << (exp_bits + mantissa_bits_count), total_bytes, byte_order)

    if value < 0:
        sign = 1
        value = -value
    else:
        sign = 0

    exponent = 0
    mantissa = value
    while mantissa >= 2.0:
        mantissa = mantissa / 2.0
        exponent = exponent + 1
    while mantissa < 1.0:
        mantissa = mantissa * 2.0
        exponent = exponent - 1

    mantissa_bits = round((mantissa - 1.0) * mantissa_scale)
    if mantissa_bits >= mantissa_scale:
        mantissa_bits = 0
        exponent = exponent + 1

    biased_exponent = exponent + bias
    bits = (sign << (exp_bits + mantissa_bits_count)) | (biased_exponent << mantissa_bits_count) | mantissa_bits
    return _float_bits_to_bytes(bits, total_bytes, byte_order)

def _unpack_ieee754(data, offset, byte_order, exp_bits, mantissa_bits_count, total_bytes):
    bias = (1 << (exp_bits - 1)) - 1
    mantissa_scale = 1 << mantissa_bits_count
    bits = _bytes_to_int(data, offset, total_bytes, byte_order)

    sign = (bits >> (exp_bits + mantissa_bits_count)) & 1
    exponent = (bits >> mantissa_bits_count) & ((1 << exp_bits) - 1)
    mantissa_bits = bits & (mantissa_scale - 1)

    if exponent == 0 and mantissa_bits == 0:
        return -0.0 if sign == 1 else 0.0

    mantissa = 1.0 + (mantissa_bits / float(mantissa_scale))
    exponent = exponent - bias

    value = mantissa
    if exponent > 0:
        i = 0
        while i < exponent:
            value = value * 2.0
            i = i + 1
    else:
        i = 0
        while i < -exponent:
            value = value / 2.0
            i = i + 1

    return -value if sign == 1 else value

def _is_negative_zero(value):
    # EL has no math.copysign and 1.0/0.0 raises rather than giving -inf,
    # so detect -0.0 via its distinct string representation instead.
    return value == 0.0 and str(value) == "-0.0"

def _pack_float(value, byte_order):
    return _pack_ieee754(value, byte_order, 8, 23, 4)

def _unpack_float(data, offset, byte_order):
    return _unpack_ieee754(data, offset, byte_order, 8, 23, 4)

def _pack_double(value, byte_order):
    return _pack_ieee754(value, byte_order, 11, 52, 8)

def _unpack_double(data, offset, byte_order):
    return _unpack_ieee754(data, offset, byte_order, 11, 52, 8)


# ============================================================================
# PACK/UNPACK FUNCTIONS
# ============================================================================

def pack(fmt, *values):
    # Pack values into binary string according to format.
    #
    # Args:
    #   fmt: Format string (e.g., "!HI" for big-endian short + int)
    #   *values: Values to pack
    #
    # Returns:
    #   Binary string (using chr() to simulate bytes)
    #
    # Format characters:
    #   Byte order: @ = < > ! (native, little, big, network)
    #   Types: b/B (byte), h/H (short), i/I (int), f (float), s (string), x (pad)
    #
    # Example:
    #   data = pack("!HI", 1, 2)  # Pack short=1, int=2 in network byte order

    parsed = _parse_format(fmt)
    byte_order = parsed[0]
    format_chars = parsed[1]

    # Convert to little-endian for @ and =
    if byte_order == "@" or byte_order == "=":
        byte_order = ">"  # Use big-endian as default

    result = ""
    value_idx = 0
    i = 0

    while i < len(format_chars):
        char = format_chars[i]

        # Check for count prefix
        if char >= "0" and char <= "9":
            count_str = ""
            while i < len(format_chars) and format_chars[i] >= "0" and format_chars[i] <= "9":
                count_str = count_str + format_chars[i]
                i = i + 1

            if i < len(format_chars):
                count = int(count_str)
                type_char = format_chars[i]

                if type_char == "x":
                    # Padding bytes
                    j = 0
                    while j < count:
                        result = result + chr(0)
                        j = j + 1
                elif type_char == "s":
                    # String
                    if value_idx < len(values):
                        string_val = values[value_idx]
                        # Pad or truncate to count bytes
                        j = 0
                        while j < count:
                            if j < len(string_val):
                                result = result + string_val[j]
                            else:
                                result = result + chr(0)
                            j = j + 1
                        value_idx = value_idx + 1
                else:
                    # Repeated type
                    j = 0
                    while j < count:
                        if value_idx < len(values):
                            val = values[value_idx]
                            if type_char == "b":
                                result = result + _pack_byte(val, true)
                            elif type_char == "B":
                                result = result + _pack_byte(val, false)
                            elif type_char == "?":
                                result = result + _pack_byte(1 if val else 0, false)
                            elif type_char == "h":
                                result = result + _pack_short(val, byte_order, true)
                            elif type_char == "H":
                                result = result + _pack_short(val, byte_order, false)
                            elif type_char == "i":
                                result = result + _pack_int(val, byte_order, true)
                            elif type_char == "I":
                                result = result + _pack_int(val, byte_order, false)
                            elif type_char == "l":
                                result = result + _pack_int(val, byte_order, true)
                            elif type_char == "L":
                                result = result + _pack_int(val, byte_order, false)
                            elif type_char == "q":
                                result = result + _pack_longlong(val, byte_order, true)
                            elif type_char == "Q":
                                result = result + _pack_longlong(val, byte_order, false)
                            elif type_char == "f":
                                result = result + _pack_float(val, byte_order)
                            elif type_char == "d":
                                result = result + _pack_double(val, byte_order)
                            value_idx = value_idx + 1
                        j = j + 1
        else:
            # Single type
            if char == "x":
                result = result + chr(0)
            elif char == "b":
                if value_idx < len(values):
                    result = result + _pack_byte(values[value_idx], true)
                    value_idx = value_idx + 1
            elif char == "B":
                if value_idx < len(values):
                    result = result + _pack_byte(values[value_idx], false)
                    value_idx = value_idx + 1
            elif char == "?":
                if value_idx < len(values):
                    result = result + _pack_byte(1 if values[value_idx] else 0, false)
                    value_idx = value_idx + 1
            elif char == "h":
                if value_idx < len(values):
                    result = result + _pack_short(values[value_idx], byte_order, true)
                    value_idx = value_idx + 1
            elif char == "H":
                if value_idx < len(values):
                    result = result + _pack_short(values[value_idx], byte_order, false)
                    value_idx = value_idx + 1
            elif char == "i":
                if value_idx < len(values):
                    result = result + _pack_int(values[value_idx], byte_order, true)
                    value_idx = value_idx + 1
            elif char == "I":
                if value_idx < len(values):
                    result = result + _pack_int(values[value_idx], byte_order, false)
                    value_idx = value_idx + 1
            elif char == "l":
                if value_idx < len(values):
                    result = result + _pack_int(values[value_idx], byte_order, true)
                    value_idx = value_idx + 1
            elif char == "L":
                if value_idx < len(values):
                    result = result + _pack_int(values[value_idx], byte_order, false)
                    value_idx = value_idx + 1
            elif char == "q":
                if value_idx < len(values):
                    result = result + _pack_longlong(values[value_idx], byte_order, true)
                    value_idx = value_idx + 1
            elif char == "Q":
                if value_idx < len(values):
                    result = result + _pack_longlong(values[value_idx], byte_order, false)
                    value_idx = value_idx + 1
            elif char == "f":
                if value_idx < len(values):
                    result = result + _pack_float(values[value_idx], byte_order)
                    value_idx = value_idx + 1
            elif char == "d":
                if value_idx < len(values):
                    result = result + _pack_double(values[value_idx], byte_order)
                    value_idx = value_idx + 1
            elif char == "s":
                # A bare "s" (no count prefix) means a 1-byte string,
                # same as Python's struct.pack("s", b"ab") == b"a".
                if value_idx < len(values):
                    string_val = values[value_idx]
                    if len(string_val) > 0:
                        result = result + string_val[0]
                    else:
                        result = result + chr(0)
                    value_idx = value_idx + 1

        i = i + 1

    # Real Python's struct.pack() returns bytes, not a str - the chr()
    # internal representation above is just an implementation detail,
    # not something that should leak out (it made print()/repr() of a
    # packed value show raw/invisible characters instead of a proper
    # b'\x01\x00'-style bytes literal).
    return bytes([ord(c) for c in result])

def unpack(fmt, data):
    # Unpack binary string according to format.
    #
    # Args:
    #   fmt: Format string
    #   data: bytes (or, for backward compatibility, a str using the
    #     chr()-per-byte internal representation pack() used to return)
    #     to unpack
    #
    # Returns:
    #   Tuple of unpacked values
    #
    # Example:
    #   values = unpack("!HI", data)  # Returns (short_val, int_val)

    if type(data) == "bytes":
        data = "".join([chr(b) for b in data])

    parsed = _parse_format(fmt)
    byte_order = parsed[0]
    format_chars = parsed[1]

    # Convert to little-endian for @ and =
    if byte_order == "@" or byte_order == "=":
        byte_order = ">"

    result = ()
    offset = 0
    i = 0

    while i < len(format_chars):
        char = format_chars[i]

        # Check for count prefix
        if char >= "0" and char <= "9":
            count_str = ""
            while i < len(format_chars) and format_chars[i] >= "0" and format_chars[i] <= "9":
                count_str = count_str + format_chars[i]
                i = i + 1

            if i < len(format_chars):
                count = int(count_str)
                type_char = format_chars[i]

                if type_char == "x":
                    # Skip padding bytes
                    offset = offset + count
                elif type_char == "s":
                    # String
                    string_val = ""
                    j = 0
                    while j < count and offset < len(data):
                        string_val = string_val + data[offset]
                        offset = offset + 1
                        j = j + 1
                    result = result + (string_val,)
                else:
                    # Repeated type
                    j = 0
                    while j < count and offset < len(data):
                        if type_char == "b":
                            result = result + (_unpack_byte(data, offset, true),)
                            offset = offset + 1
                        elif type_char == "B":
                            result = result + (_unpack_byte(data, offset, false),)
                            offset = offset + 1
                        elif type_char == "?":
                            result = result + (_unpack_byte(data, offset, false) != 0,)
                            offset = offset + 1
                        elif type_char == "h":
                            result = result + (_unpack_short(data, offset, byte_order, true),)
                            offset = offset + 2
                        elif type_char == "H":
                            result = result + (_unpack_short(data, offset, byte_order, false),)
                            offset = offset + 2
                        elif type_char == "i":
                            result = result + (_unpack_int(data, offset, byte_order, true),)
                            offset = offset + 4
                        elif type_char == "I":
                            result = result + (_unpack_int(data, offset, byte_order, false),)
                            offset = offset + 4
                        elif type_char == "l":
                            result = result + (_unpack_int(data, offset, byte_order, true),)
                            offset = offset + 4
                        elif type_char == "L":
                            result = result + (_unpack_int(data, offset, byte_order, false),)
                            offset = offset + 4
                        elif type_char == "q":
                            result = result + (_unpack_longlong(data, offset, byte_order, true),)
                            offset = offset + 8
                        elif type_char == "Q":
                            result = result + (_unpack_longlong(data, offset, byte_order, false),)
                            offset = offset + 8
                        elif type_char == "f":
                            result = result + (_unpack_float(data, offset, byte_order),)
                            offset = offset + 4
                        elif type_char == "d":
                            result = result + (_unpack_double(data, offset, byte_order),)
                            offset = offset + 8
                        j = j + 1
        else:
            # Single type
            if char == "x":
                offset = offset + 1
            elif char == "b":
                if offset < len(data):
                    result = result + (_unpack_byte(data, offset, true),)
                    offset = offset + 1
            elif char == "B":
                if offset < len(data):
                    result = result + (_unpack_byte(data, offset, false),)
                    offset = offset + 1
            elif char == "?":
                if offset < len(data):
                    result = result + (_unpack_byte(data, offset, false) != 0,)
                    offset = offset + 1
            elif char == "h":
                if offset + 1 < len(data):
                    result = result + (_unpack_short(data, offset, byte_order, true),)
                    offset = offset + 2
            elif char == "H":
                if offset + 1 < len(data):
                    result = result + (_unpack_short(data, offset, byte_order, false),)
                    offset = offset + 2
            elif char == "i":
                if offset + 3 < len(data):
                    result = result + (_unpack_int(data, offset, byte_order, true),)
                    offset = offset + 4
            elif char == "I":
                if offset + 3 < len(data):
                    result = result + (_unpack_int(data, offset, byte_order, false),)
                    offset = offset + 4
            elif char == "l":
                if offset + 3 < len(data):
                    result = result + (_unpack_int(data, offset, byte_order, true),)
                    offset = offset + 4
            elif char == "L":
                if offset + 3 < len(data):
                    result = result + (_unpack_int(data, offset, byte_order, false),)
                    offset = offset + 4
            elif char == "q":
                if offset + 7 < len(data):
                    result = result + (_unpack_longlong(data, offset, byte_order, true),)
                    offset = offset + 8
            elif char == "Q":
                if offset + 7 < len(data):
                    result = result + (_unpack_longlong(data, offset, byte_order, false),)
                    offset = offset + 8
            elif char == "f":
                if offset + 3 < len(data):
                    result = result + (_unpack_float(data, offset, byte_order),)
                    offset = offset + 4
            elif char == "d":
                if offset + 7 < len(data):
                    result = result + (_unpack_double(data, offset, byte_order),)
                    offset = offset + 8
            elif char == "s":
                # A bare "s" (no count prefix) means a 1-byte string.
                if offset < len(data):
                    result = result + (data[offset],)
                    offset = offset + 1

        i = i + 1

    return result


def pack_into(fmt, buffer, offset, *values):
    # Pack values into an existing writable buffer at the given offset,
    # matching Python's struct.pack_into (which returns None).
    data = pack(fmt, *values)
    i = 0
    while i < len(data):
        buffer[offset + i] = data[i]
        i = i + 1


def unpack_from(fmt, buffer, offset=0):
    # Unpack starting at `offset` in buffer (bytes/bytearray/list of
    # byte values).
    chunk = buffer[offset:]
    if type(chunk) != "bytes":
        chunk = bytes(chunk)
    return unpack(fmt, chunk)


class error:
    # Mirrors Python's struct.error exception type name (an EL class,
    # since EL can't subclass native exception types).
    pass


def iter_unpack(fmt, buffer):
    # Iterate over unpacked tuples, starting at successive positions -
    # returned as a list here (matching this overlay's function style).
    if type(buffer) != "bytes":
        buffer = bytes(buffer)
    size = calcsize(fmt)
    results = []
    i = 0
    while i + size <= len(buffer):
        results = append(results, unpack(fmt, buffer[i:i + size]))
        i = i + size
    return results


# Aliases so Struct's methods (named the same as the module functions
# for API parity) can still reach the module-level implementations.
_pack_fn = pack
_unpack_fn = unpack
_pack_into_fn = pack_into
_unpack_from_fn = unpack_from


class Struct:
    # struct.Struct(fmt): compiled-format object with .size/.pack/.unpack/
    # .pack_into/.unpack_from, delegating to this module's functions.
    def __init__(fmt):
        self.format = fmt
        self.size = calcsize(fmt)

    def pack(*values):
        return _pack_fn(self.format, *values)

    def unpack(buffer):
        return _unpack_fn(self.format, buffer)

    def pack_into(buffer, offset, *values):
        return _pack_into_fn(self.format, buffer, offset, *values)

    def unpack_from(buffer, offset=0):
        return _unpack_from_fn(self.format, buffer, offset)
