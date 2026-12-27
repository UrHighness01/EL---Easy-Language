# Pure EL Semver Module
# Semantic versioning parsing and comparison without Python FFI
#
# API:
#   semver.parse(version_str) -> dict with major, minor, patch, prerelease, build
#   semver.compare(v1, v2) -> -1, 0, or 1
#   semver.gt(v1, v2) -> bool
#   semver.lt(v1, v2) -> bool
#   semver.eq(v1, v2) -> bool
#   semver.valid(version_str) -> bool
#   semver.satisfies(version, constraint) -> bool (supports ^, ~, >=, >, <=, <)
#   semver.inc_major(version) -> next major
#   semver.inc_minor(version) -> next minor
#   semver.inc_patch(version) -> next patch

def parse(version_str):
    s = str(version_str)
    result = {"major": 0, "minor": 0, "patch": 0, "prerelease": null, "build": null}

    # Split off build metadata
    build_part = null
    build_pos = find(s, "+")
    if build_pos >= 0:
        build_part = s[build_pos + 1:]
        s = s[0:build_pos]

    # Split off prerelease
    pre_part = null
    pre_pos = find(s, "-")
    if pre_pos >= 0:
        pre_part = s[pre_pos + 1:]
        s = s[0:pre_pos]

    # Parse major.minor.patch
    parts = split(s, ".")
    if len(parts) >= 1:
        result["major"] = int(parts[0])
    if len(parts) >= 2:
        result["minor"] = int(parts[1])
    if len(parts) >= 3:
        result["patch"] = int(parts[2])

    result["prerelease"] = pre_part
    result["build"] = build_part
    result["_original"] = version_str
    return result

def _cmp_num(a, b):
    if a < b:
        return -1
    if a > b:
        return 1
    return 0

def _cmp_prerelease(pre1, pre2):
    if pre1 == null and pre2 == null:
        return 0
    if pre1 == null:
        return 1  # release > prerelease
    if pre2 == null:
        return -1

    p1_parts = split(pre1, ".")
    p2_parts = split(pre2, ".")

    i = 0
    while i < len(p1_parts) and i < len(p2_parts):
        a = p1_parts[i]
        b = p2_parts[i]
        if isdigit(a) and isdigit(b):
            c = _cmp_num(int(a), int(b))
        elif isdigit(a):
            c = -1  # numeric < alphanumeric
        elif isdigit(b):
            c = 1
        else:
            if a < b:
                c = -1
            elif a > b:
                c = 1
            else:
                c = 0
        if c != 0:
            return c
        i = i + 1

    if len(p1_parts) < len(p2_parts):
        return -1
    if len(p1_parts) > len(p2_parts):
        return 1
    return 0

def compare(v1, v2):
    p1 = parse(v1)
    p2 = parse(v2)

    c = _cmp_num(p1["major"], p2["major"])
    if c != 0:
        return c
    c = _cmp_num(p1["minor"], p2["minor"])
    if c != 0:
        return c
    c = _cmp_num(p1["patch"], p2["patch"])
    if c != 0:
        return c
    return _cmp_prerelease(p1["prerelease"], p2["prerelease"])

def gt(v1, v2):
    return compare(v1, v2) > 0

def lt(v1, v2):
    return compare(v1, v2) < 0

def eq(v1, v2):
    return compare(v1, v2) == 0

def valid(version_str):
    try:
        p = parse(version_str)
        if p["major"] < 0 or p["minor"] < 0 or p["patch"] < 0:
            return false
        return true
    except e:
        return false

def inc_major(version):
    p = parse(version)
    return str(p["major"] + 1) + ".0.0"

def inc_minor(version):
    p = parse(version)
    return str(p["major"]) + "." + str(p["minor"] + 1) + ".0"

def inc_patch(version):
    p = parse(version)
    return str(p["major"]) + "." + str(p["minor"]) + "." + str(p["patch"] + 1)

def _match_version(version, constraint_major, constraint_minor, constraint_patch):
    c = compare(version, str(constraint_major) + "." + str(constraint_minor) + "." + str(constraint_patch))
    return c

def satisfies(version, constraint):
    c = str(constraint)
    if c[0] == "^":
        p = parse(c[1:])
        v = parse(version)
        if compare(version, c[1:]) < 0:
            return false
        # Caret ranges treat a leading zero as narrowing the "stable" part:
        # ^1.2.3 allows any 1.x.y >= 1.2.3, but ^0.2.3 only allows 0.2.x
        # (minor acts as the stable digit), and ^0.0.3 only allows 0.0.3
        # itself (patch is the stable digit). This matches node-semver.
        if p["major"] > 0:
            return v["major"] == p["major"]
        if p["minor"] > 0:
            return v["major"] == 0 and v["minor"] == p["minor"]
        return v["major"] == 0 and v["minor"] == 0 and v["patch"] == p["patch"]
    if c[0] == "~":
        p = parse(c[1:])
        v = parse(version)
        if v["major"] == p["major"] and v["minor"] == p["minor"]:
            if v["patch"] >= p["patch"]:
                return true
        return false
    if c[0:2] == ">=":
        return compare(version, c[2:]) >= 0
    if c[0:2] == "<=":
        return compare(version, c[2:]) <= 0
    if c[0] == ">":
        return compare(version, c[1:]) > 0
    if c[0] == "<":
        return compare(version, c[1:]) < 0
    return eq(version, constraint)

def format(v):
    result = str(v["major"]) + "." + str(v["minor"]) + "." + str(v["patch"])
    if v["prerelease"] != null:
        result = result + "-" + v["prerelease"]
    if v["build"] != null:
        result = result + "+" + v["build"]
    return result
