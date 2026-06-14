# Pure EL Type Checking/Matchers Module

def is_type(val, t):
    return type(val) == t

def is_list(val):
    return type(val) == "list"

def is_dict(val):
    return type(val) == "dict"

def is_str(val):
    return type(val) == "str"

def is_int(val):
    return type(val) == "int"

def is_float(val):
    return type(val) == "float"

def is_bool(val):
    return type(val) == "bool"

def is_null(val):
    return val == null

def is_number(val):
    return type(val) == "int" or type(val) == "float"

def is_empty(val):
    if type(val) == "list" or type(val) == "str":
        return len(val) == 0
    if type(val) == "dict":
        cnt = 0
        for k in val:
            cnt = cnt + 1
        return cnt == 0
    return false

def is_truthy(val):
    return bool(val)
