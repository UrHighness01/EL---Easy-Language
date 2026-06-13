# Pure EL Unittest Module
# Self-hosting test runner without Python FFI
#
# API:
#   unittest.TestCase(name) -> test_case dict
#   unittest.assertEqual(a, b, msg) -> null or raises
#   unittest.assertNotEqual(a, b, msg)
#   unittest.assertTrue(expr, msg)
#   unittest.assertFalse(expr, msg)
#   unittest.assertIn(item, container, msg)
#   unittest.assertNotIn(item, container, msg)
#   unittest.assertAlmostEqual(a, b, places, msg)
#   unittest.assertRaises(exc_type, fn, args)
#   unittest.run_test(name, fn) -> result dict
#   unittest.run_all(test_cases) -> results dict
#   unittest.summary(results) -> string

def _type_name(val):
    t = type(val)
    if t == "int":
        return "int"
    if t == "float":
        return "float"
    if t == "str":
        return "str"
    if t == "bool":
        return "bool"
    if t == "list":
        return "list"
    if t == "dict":
        return "dict"
    return "unknown"

def _format_value(val):
    return str(val)

def TestCase(name):
    tc = {}
    tc["name"] = str(name)
    tc["passed"] = 0
    tc["failed"] = 0
    tc["errors"] = 0
    tc["assertions"] = 0
    return tc

def assertEqual(a, b, msg):
    if a != b:
        if msg != null:
            raise "AssertionError: " + str(msg) + " — " + _format_value(a) + " != " + _format_value(b)
        raise "AssertionError: " + _format_value(a) + " != " + _format_value(b)

def assertNotEqual(a, b, msg):
    if a == b:
        if msg != null:
            raise "AssertionError: " + str(msg) + " — " + _format_value(a) + " == " + _format_value(b)
        raise "AssertionError: " + _format_value(a) + " == " + _format_value(b)

def assertTrue(expr, msg):
    if not expr:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: expected true, got false"

def assertFalse(expr, msg):
    if expr:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: expected false, got true"

def assertIn(item, container, msg):
    found = false
    if type(container) == "str":
        found = item in container
    elif type(container) == "list":
        i = 0
        while i < len(container):
            if container[i] == item:
                found = true
                break
            i = i + 1
    elif type(container) == "dict":
        found = item in container
    if not found:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: " + _format_value(item) + " not in " + _format_value(container)

def assertNotIn(item, container, msg):
    found = false
    if type(container) == "str":
        found = item in container
    elif type(container) == "list":
        i = 0
        while i < len(container):
            if container[i] == item:
                found = true
                break
            i = i + 1
    elif type(container) == "dict":
        found = item in container
    if found:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: " + _format_value(item) + " in " + _format_value(container)

def assertAlmostEqual(a, b, places, msg):
    factor = 10 ** places
    ra = int(a * factor + 0.5)
    rb = int(b * factor + 0.5)
    if ra != rb:
        if msg != null:
            raise "AssertionError: " + str(msg)
        raise "AssertionError: " + _format_value(a) + " != " + _format_value(b) + " within " + str(places) + " places"

def assertRaises(exc_type, fn, args):
    try:
        if len(args) > 0:
            fn(args[0])
        else:
            fn()
    except e:
        return null
    raise "AssertionError: expected exception but none raised"

def run_test(name, fn):
    result = {}
    result["name"] = str(name)
    tc = TestCase(name)
    try:
        fn(tc)
        result["status"] = "passed"
        result["message"] = null
        tc["passed"] = tc["passed"] + 1
    except e:
        result["status"] = "failed"
        result["message"] = str(e)

    return result

def run_all(test_cases):
    results = {}
    results["total"] = len(test_cases)
    results["passed"] = 0
    results["failed"] = 0
    results["errors"] = 0
    results["details"] = []

    i = 0
    while i < len(test_cases):
        tc = test_cases[i]
        if "fn" in tc:
            r = run_test(tc["name"], tc["fn"])
            if r["status"] == "passed":
                results["passed"] = results["passed"] + 1
            elif r["status"] == "failed":
                results["failed"] = results["failed"] + 1
            elif r["status"] == "error":
                results["errors"] = results["errors"] + 1
            results["details"] = append(results["details"], r)
        i = i + 1

    return results

def summary(results):
    lines = []
    append(lines, "=" * 40)
    append(lines, "Test Results")
    append(lines, "-" * 40)
    append(lines, "Total:  " + str(results["total"]))
    append(lines, "Passed: " + str(results["passed"]))
    append(lines, "Failed: " + str(results["failed"]))
    append(lines, "Errors: " + str(results["errors"]))
    append(lines, "=" * 40)

    if "details" in results:
        i = 0
        while i < len(results["details"]):
            d = results["details"][i]
            append(lines, d["name"] + ": " + d["status"])
            if d["message"] != null:
                append(lines, "  " + str(d["message"]))
            i = i + 1

    return join("\n", lines)
