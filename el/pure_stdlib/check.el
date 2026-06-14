# Pure EL Check Module — assertion/validation helpers for tests

def equal(a, b, msg=null):
    if a != b:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: " + str(a) + " != " + str(b)

def not_equal(a, b, msg=null):
    if a == b:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: " + str(a) + " == " + str(b)

def ok(expr, msg=null):
    if not expr:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: expected true"

def not_ok(expr, msg=null):
    if expr:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: expected false"

def is_none(val, msg=null):
    if val != null:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: expected null"

def is_not_none(val, msg=null):
    if val == null:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: expected non-null"

def greater(a, b, msg=null):
    if a <= b:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: " + str(a) + " <= " + str(b)

def less(a, b, msg=null):
    if a >= b:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: " + str(a) + " >= " + str(b)

def near(a, b, epsilon=0.001, msg=null):
    d = abs(float(a) - float(b))
    if d > float(epsilon):
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: " + str(a) + " != " + str(b) + " within " + str(epsilon)

def in_list(item, lst, msg=null):
    found = false
    i = 0
    while i < len(lst):
        if lst[i] == item:
            found = true
            break
        i = i + 1
    if not found:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: " + str(item) + " not in list"
