# Pure EL CRC Module — CRC checksum functions

def crc8(data):
    crc = 0
    i = 0
    while i < len(data):
        crc = (crc ^ ord(data[i])) & 0xFF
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
    crc = 0xFFFF
    i = 0
    while i < len(data):
        crc = (crc ^ ord(data[i])) & 0xFFFF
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
    a = 1
    b = 0
    i = 0
    while i < len(data):
        a = (a + ord(data[i])) % MOD_ADLER
        b = (b + a) % MOD_ADLER
        i = i + 1
    return (b << 16) | a
