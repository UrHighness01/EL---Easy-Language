# Pure EL CRC Module — CRC checksum functions
#
# These implement specific standard byte-oriented checksum algorithms
# (CRC-8, CRC-16/MODBUS, Adler-32). They used to checksum ord(c) - the
# Unicode codepoint - directly, which only matches the real algorithm
# for ASCII input; any non-ASCII character (more than one UTF-8 byte)
# produced a value that diverges from the named algorithm computed over
# the string's real UTF-8 bytes (e.g. in zlib.adler32, or another tool).
# Checksumming the UTF-8 byte sequence instead fixes that for all input.

def crc8(data):
    bytes_data = data.encode("utf-8")
    crc = 0
    i = 0
    while i < len(bytes_data):
        crc = (crc ^ bytes_data[i]) & 0xFF
        j = 0
        while j < 8:
            if crc & 0x80:
                crc = ((crc << 1) ^ 0x07) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
            j = j + 1
        i = i + 1
    return crc

def crc16(data):
    bytes_data = data.encode("utf-8")
    crc = 0xFFFF
    i = 0
    while i < len(bytes_data):
        crc = (crc ^ bytes_data[i]) & 0xFFFF
        j = 0
        while j < 8:
            if crc & 0x0001:
                crc = ((crc >> 1) ^ 0xA001) & 0xFFFF
            else:
                crc = (crc >> 1) & 0xFFFF
            j = j + 1
        i = i + 1
    return crc

def adler32(data):
    MOD_ADLER = 65521
    bytes_data = data.encode("utf-8")
    a = 1
    b = 0
    i = 0
    while i < len(bytes_data):
        a = (a + bytes_data[i]) % MOD_ADLER
        b = (b + a) % MOD_ADLER
        i = i + 1
    return (b << 16) | a
