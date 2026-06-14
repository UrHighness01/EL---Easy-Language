# Pure EL Geography Module

def _build():
    d = {}
    d["US"] = "United States"
    d["GB"] = "United Kingdom"
    d["CA"] = "Canada"
    d["AU"] = "Australia"
    d["DE"] = "Germany"
    d["FR"] = "France"
    d["IT"] = "Italy"
    d["ES"] = "Spain"
    d["JP"] = "Japan"
    d["CN"] = "China"
    d["IN"] = "India"
    return d

_COUNTRIES = _build()

def country_name(code):
    s = str(code)
    if s in _COUNTRIES:
        return _COUNTRIES[s]
    return null

def country_code(name):
    for k in _COUNTRIES:
        if _COUNTRIES[k] == name:
            return k
    return null
