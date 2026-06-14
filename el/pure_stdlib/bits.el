# Pure EL Bits Module
# Bit-level operations without Python FFI

def get(value, pos):
    return (int(value) >> int(pos)) & 1

def set(value, pos):
    return int(value) | (1 << int(pos))

def clear(value, pos):
    return int(value) & ~(1 << int(pos))

def toggle(value, pos):
    return int(value) ^ (1 << int(pos))

def mask(value, mask_bits):
    return int(value) & int(mask_bits)

def set_mask(value, mask_bits):
    return int(value) | int(mask_bits)

def clear_mask(value, mask_bits):
    return int(value) & ~int(mask_bits)

def toggle_mask(value, mask_bits):
    return int(value) ^ int(mask_bits)

def popcount(value):
    n = int(value)
    count = 0
    while n:
        count = count + 1
        n = n & (n - 1)
    return count

def leading_zeros(value, width=32):
    n = int(value)
    w = int(width)
    i = w - 1
    while i >= 0:
        if (n >> i) & 1:
            return w - 1 - i
        i = i - 1
    return w

def rotate_left(value, shift, width=32):
    n = int(value)
    s = int(shift) % int(width)
    w = int(width)
    mask_all = (1 << w) - 1
    return ((n << s) | (n >> (w - s))) & mask_all

def rotate_right(value, shift, width=32):
    n = int(value)
    s = int(shift) % int(width)
    w = int(width)
    mask_all = (1 << w) - 1
    return ((n >> s) | (n << (w - s))) & mask_all

def zero_count(value, width=32):
    n = int(value)
    w = int(width)
    mask_all = (1 << w) - 1
    return w - popcount(n & mask_all)

def has_bit(value, pos):
    return (int(value) >> int(pos)) & 1 == 1
