# Pure EL Base64 Encoder/Decoder CLI tool

import base64

def encode_file(filepath):
    content = read_text(filepath)
    return base64.b64encode_str(content)

def decode_file(filepath):
    content = read_text(filepath)
    return base64.b64decode_str(strip(content))

def encode_stdin():
    line = input()
    return base64.b64encode_str(line)

def decode_stdin():
    line = input()
    return base64.b64decode_str(line)
