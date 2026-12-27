# MessagePack encoding/decoding for EL.
# Implements MessagePack binary serialization format.
# All implementations are pure EL with no Python dependencies.
# Reference: MessagePack specification (msgpack.org)

import struct


# ============================================================================
# MESSAGE PACK ENCODING
# ============================================================================

def msgpack_encode(obj):
    # Encode Python object to MessagePack binary format.
    #
    # Args:
    #   obj: Object to encode (int, float, str, bool, None, list, dict)
    #
    # Returns:
    #   Binary string representation
    #
    # Supported types:
    #   - Integers: positive fixint, negative fixint, int8/16/32
    #   - Floats: float32 (simplified)
    #   - Strings: fixstr, str8/16
    #   - Booleans: true/false
    #   - None: nil
    #   - Lists: fixarray, array16
    #   - Dicts: fixmap, map16
    #
    # Example:
    #   data = msgpack_encode({"name": "Alice", "age": 30})

    # Check type first to avoid integer/boolean confusion
    obj_type = type(obj)

    # Null/None - must check before type since null has type "NoneType"
    if obj == null:
        return chr(0xc0)

    # Boolean - type check to avoid 0/1 confusion with integers
    if obj_type == "bool":
        if obj == true:
            return chr(0xc3)
        else:
            return chr(0xc2)

    # Integer
    if obj_type == "int":
        if obj >= 0 and obj <= 127:
            # Positive fixint (0x00 - 0x7f)
            return chr(obj)
        elif obj >= -32 and obj < 0:
            # Negative fixint (0xe0 - 0xff)
            return chr(256 + obj)
        elif obj >= -128 and obj < 0:
            # int8 (0xd0)
            val = 256 + obj
            return chr(0xd0) + chr(val)
        elif obj >= 0 and obj <= 255:
            # uint8 (0xcc)
            return chr(0xcc) + chr(obj)
        elif obj >= -32768 and obj < 0:
            # int16 (0xd1)
            val = 65536 + obj
            high = val // 256
            low = val % 256
            return chr(0xd1) + chr(high) + chr(low)
        elif obj >= 0 and obj <= 65535:
            # uint16 (0xcd)
            high = obj // 256
            low = obj % 256
            return chr(0xcd) + chr(high) + chr(low)
        elif obj >= -2147483648 and obj < 0:
            # int32 (0xd2)
            val = 4294967296 + obj
            byte1 = val // 16777216
            byte2 = (val // 65536) % 256
            byte3 = (val // 256) % 256
            byte4 = val % 256
            return chr(0xd2) + chr(byte1) + chr(byte2) + chr(byte3) + chr(byte4)
        elif obj >= 0 and obj <= 4294967295:
            # uint32 (0xce)
            byte1 = obj // 16777216
            byte2 = (obj // 65536) % 256
            byte3 = (obj // 256) % 256
            byte4 = obj % 256
            return chr(0xce) + chr(byte1) + chr(byte2) + chr(byte3) + chr(byte4)
        elif obj >= -9223372036854775808 and obj < 0:
            # int64 (0xd3) - values below int32 min used to silently wrap
            # through the uint32 branch's "% 4294967296", producing a
            # byte-corrupt, wrongly-typed encoding instead of a real int64.
            val = 18446744073709551616 + obj
            result = chr(0xd3)
            shift = 56
            while shift >= 0:
                result = result + chr((val // (2 ** shift)) % 256)
                shift = shift - 8
            return result
        else:
            # uint64 (0xcf) - values above uint32 max used to silently wrap
            # through "obj % 4294967296" in the old uint32 branch, which
            # produced a byte-corrupt, wrongly-typed encoding instead of a
            # real uint64.
            val = obj % 18446744073709551616
            result = chr(0xcf)
            shift = 56
            while shift >= 0:
                result = result + chr((val // (2 ** shift)) % 256)
                shift = shift - 8
            return result

    # Float - float64 (0xcb), real IEEE 754 big-endian encoding so this
    # round-trips with real msgpack implementations (it used to encode the
    # float's str() as a msgpack *string*, which any other decoder would
    # read back as text, not a number).
    if obj_type == "float":
        # struct.pack() returns real bytes - this module builds its
        # whole message as a str internally (one chr() per byte,
        # converted to real bytes only at the very end), so convert
        # back to that representation here rather than at every caller.
        packed = struct.pack(">d", obj)
        return chr(0xcb) + "".join([chr(b) for b in packed])

    # String
    if obj_type == "str":
        length = len(obj)

        if length <= 31:
            # fixstr (0xa0 - 0xbf)
            result = chr(0xa0 + length)
        elif length <= 255:
            # str8 (0xd9)
            result = chr(0xd9) + chr(length)
        elif length <= 65535:
            # str16 (0xda) - lengths above 65535 used to still land here,
            # overflowing the 2-byte header (high = length // 256 > 255)
            # and producing a byte-corrupt, wrongly-sized header instead
            # of a real str32.
            high = length // 256
            low = length % 256
            result = chr(0xda) + chr(high) + chr(low)
        else:
            # str32 (0xdb)
            result = chr(0xdb)
            shift = 24
            while shift >= 0:
                result = result + chr((length // (2 ** shift)) % 256)
                shift = shift - 8

        # Append string bytes
        i = 0
        while i < length:
            result = result + obj[i]
            i = i + 1

        return result

    # List
    if obj_type == "list":
        length = len(obj)

        if length <= 15:
            # fixarray (0x90 - 0x9f)
            result = chr(0x90 + length)
        elif length <= 65535:
            # array16 (0xdc) - lengths above 65535 used to still land here,
            # overflowing the 2-byte header the same way str16 did.
            high = length // 256
            low = length % 256
            result = chr(0xdc) + chr(high) + chr(low)
        else:
            # array32 (0xdd)
            result = chr(0xdd)
            shift = 24
            while shift >= 0:
                result = result + chr((length // (2 ** shift)) % 256)
                shift = shift - 8

        # Encode each element
        i = 0
        while i < length:
            result = result + msgpack_encode(obj[i])
            i = i + 1

        return result

    # Dict
    if obj_type == "dict":
        # Count keys
        count = 0
        for key in obj:
            count = count + 1

        if count <= 15:
            # fixmap (0x80 - 0x8f)
            result = chr(0x80 + count)
        elif count <= 65535:
            # map16 (0xde) - counts above 65535 used to still land here,
            # overflowing the 2-byte header the same way str16 did.
            high = count // 256
            low = count % 256
            result = chr(0xde) + chr(high) + chr(low)
        else:
            # map32 (0xdf)
            result = chr(0xdf)
            shift = 24
            while shift >= 0:
                result = result + chr((count // (2 ** shift)) % 256)
                shift = shift - 8

        # Encode each key-value pair
        for key in obj:
            result = result + msgpack_encode(key)
            result = result + msgpack_encode(obj[key])

        return result

    # Unknown type - raise error
    return null


# ============================================================================
# MESSAGE PACK DECODING
# ============================================================================

def msgpack_decode(data):
    # Decode MessagePack binary format to Python object.
    #
    # Args:
    #   data: Binary string to decode
    #
    # Returns:
    #   Decoded object (int, float, str, bool, None, list, dict)
    #
    # Example:
    #   obj = msgpack_decode(binary_data)

    result = _msgpack_decode_value(data, 0)
    return result[0]


def _msgpack_decode_value(data, offset):
    # Decode a single value from data starting at offset.
    # Returns [value, new_offset].

    if offset >= len(data):
        return [null, offset]

    marker = ord(data[offset])

    # Positive fixint (0x00 - 0x7f)
    if marker >= 0x00 and marker <= 0x7f:
        return [marker, offset + 1]

    # fixmap (0x80 - 0x8f)
    if marker >= 0x80 and marker <= 0x8f:
        count = marker - 0x80
        result = {}
        off = offset + 1
        fixmap_idx = 0
        while fixmap_idx < count:
            key_pair = _msgpack_decode_value(data, off)
            key = key_pair[0]
            off = key_pair[1]
            val_pair = _msgpack_decode_value(data, off)
            val = val_pair[0]
            off = val_pair[1]
            result[key] = val
            fixmap_idx = fixmap_idx + 1
        return [result, off]

    # fixarray (0x90 - 0x9f)
    if marker >= 0x90 and marker <= 0x9f:
        count = marker - 0x90
        result = []
        off = offset + 1
        fixarray_idx = 0
        while fixarray_idx < count:
            elem_pair = _msgpack_decode_value(data, off)
            elem = elem_pair[0]
            off = elem_pair[1]
            result.append(elem)
            fixarray_idx = fixarray_idx + 1
        return [result, off]

    # fixstr (0xa0 - 0xbf)
    if marker >= 0xa0 and marker <= 0xbf:
        length = marker - 0xa0
        str_data = data[offset + 1:offset + 1 + length]
        return [str_data, offset + 1 + length]

    # nil (0xc0)
    if marker == 0xc0:
        return [null, offset + 1]

    # false (0xc2)
    if marker == 0xc2:
        return [false, offset + 1]

    # true (0xc3)
    if marker == 0xc3:
        return [true, offset + 1]

    # float32 (0xca)
    if marker == 0xca:
        value = struct.unpack(">f", data[offset + 1:offset + 5])[0]
        return [value, offset + 5]

    # float64 (0xcb)
    if marker == 0xcb:
        value = struct.unpack(">d", data[offset + 1:offset + 9])[0]
        return [value, offset + 9]

    # uint8 (0xcc)
    if marker == 0xcc:
        value = ord(data[offset + 1])
        return [value, offset + 2]

    # uint16 (0xcd)
    if marker == 0xcd:
        high = ord(data[offset + 1])
        low = ord(data[offset + 2])
        value = high * 256 + low
        return [value, offset + 3]

    # uint32 (0xce)
    if marker == 0xce:
        byte1 = ord(data[offset + 1])
        byte2 = ord(data[offset + 2])
        byte3 = ord(data[offset + 3])
        byte4 = ord(data[offset + 4])
        value = byte1 * 16777216 + byte2 * 65536 + byte3 * 256 + byte4
        return [value, offset + 5]

    # int8 (0xd0)
    if marker == 0xd0:
        value = ord(data[offset + 1])
        if value >= 128:
            value = value - 256
        return [value, offset + 2]

    # int16 (0xd1)
    if marker == 0xd1:
        high = ord(data[offset + 1])
        low = ord(data[offset + 2])
        value = high * 256 + low
        if value >= 32768:
            value = value - 65536
        return [value, offset + 3]

    # int32 (0xd2)
    if marker == 0xd2:
        byte1 = ord(data[offset + 1])
        byte2 = ord(data[offset + 2])
        byte3 = ord(data[offset + 3])
        byte4 = ord(data[offset + 4])
        value = byte1 * 16777216 + byte2 * 65536 + byte3 * 256 + byte4
        if value >= 2147483648:
            value = value - 4294967296
        return [value, offset + 5]

    # uint64 (0xcf)
    if marker == 0xcf:
        value = 0
        i = 0
        while i < 8:
            value = value * 256 + ord(data[offset + 1 + i])
            i = i + 1
        return [value, offset + 9]

    # int64 (0xd3)
    if marker == 0xd3:
        value = 0
        i = 0
        while i < 8:
            value = value * 256 + ord(data[offset + 1 + i])
            i = i + 1
        if value >= 9223372036854775808:
            value = value - 18446744073709551616
        return [value, offset + 9]

    # str8 (0xd9)
    if marker == 0xd9:
        length = ord(data[offset + 1])
        str_data = data[offset + 2:offset + 2 + length]
        return [str_data, offset + 2 + length]

    # str16 (0xda)
    if marker == 0xda:
        high = ord(data[offset + 1])
        low = ord(data[offset + 2])
        length = high * 256 + low
        str_data = data[offset + 3:offset + 3 + length]
        return [str_data, offset + 3 + length]

    # str32 (0xdb)
    if marker == 0xdb:
        length = 0
        i = 0
        while i < 4:
            length = length * 256 + ord(data[offset + 1 + i])
            i = i + 1
        str_data = data[offset + 5:offset + 5 + length]
        return [str_data, offset + 5 + length]

    # array16 (0xdc)
    if marker == 0xdc:
        high = ord(data[offset + 1])
        low = ord(data[offset + 2])
        count = high * 256 + low
        result = []
        off = offset + 3
        array16_idx = 0
        while array16_idx < count:
            elem_pair = _msgpack_decode_value(data, off)
            elem = elem_pair[0]
            off = elem_pair[1]
            result.append(elem)
            array16_idx = array16_idx + 1
        return [result, off]

    # array32 (0xdd)
    if marker == 0xdd:
        count = 0
        i = 0
        while i < 4:
            count = count * 256 + ord(data[offset + 1 + i])
            i = i + 1
        result = []
        off = offset + 5
        array32_idx = 0
        while array32_idx < count:
            elem_pair = _msgpack_decode_value(data, off)
            elem = elem_pair[0]
            off = elem_pair[1]
            result.append(elem)
            array32_idx = array32_idx + 1
        return [result, off]

    # map16 (0xde)
    if marker == 0xde:
        high = ord(data[offset + 1])
        low = ord(data[offset + 2])
        count = high * 256 + low
        result = {}
        off = offset + 3
        map16_idx = 0
        while map16_idx < count:
            key_pair = _msgpack_decode_value(data, off)
            key = key_pair[0]
            off = key_pair[1]
            val_pair = _msgpack_decode_value(data, off)
            val = val_pair[0]
            off = val_pair[1]
            result[key] = val
            map16_idx = map16_idx + 1
        return [result, off]

    # map32 (0xdf)
    if marker == 0xdf:
        count = 0
        i = 0
        while i < 4:
            count = count * 256 + ord(data[offset + 1 + i])
            i = i + 1
        result = {}
        off = offset + 5
        map32_idx = 0
        while map32_idx < count:
            key_pair = _msgpack_decode_value(data, off)
            key = key_pair[0]
            off = key_pair[1]
            val_pair = _msgpack_decode_value(data, off)
            val = val_pair[0]
            off = val_pair[1]
            result[key] = val
            map32_idx = map32_idx + 1
        return [result, off]

    # Negative fixint (0xe0 - 0xff)
    if marker >= 0xe0 and marker <= 0xff:
        return [marker - 256, offset + 1]

    # Unknown format
    return [null, offset + 1]


# ============================================================================
# CONVENIENCE WRAPPERS
# ============================================================================

def msgpack_packb(obj):
    # Convenience wrapper for msgpack_encode (pack bytes).
    #
    # Args:
    #   obj: Object to encode
    #
    # Returns:
    #   Binary string
    #
    # Example:
    #   data = msgpack_packb({"key": "value"})

    return msgpack_encode(obj)

def msgpack_unpackb(data):
    # Convenience wrapper for msgpack_decode (returns just the object).
    #
    # Args:
    #   data: Binary string to unpack
    #
    # Returns:
    #   Decoded object
    #
    # Example:
    #   obj = msgpack_unpackb(data)

    result = msgpack_decode(data)
    return result
