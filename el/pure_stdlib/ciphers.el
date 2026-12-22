# Pure EL Crypto Module — basic cipher utilities

def caesar_encrypt(text, shift):
    result = ""
    i = 0
    while i < len(text):
        ch = text[i]
        if ch >= "a" and ch <= "z":
            n = (ord(ch) - 97 + int(shift)) % 26 + 97
            result = result + chr(n)
        elif ch >= "A" and ch <= "Z":
            n = (ord(ch) - 65 + int(shift)) % 26 + 65
            result = result + chr(n)
        else:
            result = result + ch
        i = i + 1
    return result

def caesar_decrypt(text, shift):
    return caesar_encrypt(text, -int(shift))

def rot13(text):
    return caesar_encrypt(text, 13)

def xor_cipher(text, key):
    result = ""
    i = 0
    while i < len(text):
        k = ord(key[i % len(key)])
        result = result + chr(ord(text[i]) ^ k)
        i = i + 1
    return result

def xor_cipher_str(text, key):
    return xor_cipher(text, key)

def vigenere_encrypt(text, key):
    result = ""
    k = lower(str(key))
    ki = 0
    i = 0
    while i < len(text):
        ch = text[i]
        shift = ord(k[ki % len(k)]) - 97
        if ch >= "a" and ch <= "z":
            n = (ord(ch) - 97 + shift) % 26 + 97
            result = result + chr(n)
            ki = ki + 1
        elif ch >= "A" and ch <= "Z":
            n = (ord(ch) - 65 + shift) % 26 + 65
            result = result + chr(n)
            ki = ki + 1
        else:
            result = result + ch
        i = i + 1
    return result

def vigenere_decrypt(text, key):
    result = ""
    k = lower(str(key))
    ki = 0
    i = 0
    while i < len(text):
        ch = text[i]
        shift = ord(k[ki % len(k)]) - 97
        if ch >= "a" and ch <= "z":
            n = (ord(ch) - 97 - shift + 26) % 26 + 97
            result = result + chr(n)
            ki = ki + 1
        elif ch >= "A" and ch <= "Z":
            n = (ord(ch) - 65 - shift + 26) % 26 + 65
            result = result + chr(n)
            ki = ki + 1
        else:
            result = result + ch
        i = i + 1
    return result
