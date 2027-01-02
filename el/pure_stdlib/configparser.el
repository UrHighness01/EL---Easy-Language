# Pure EL INI Parser Module - INI config in pure EL

DEFAULTSECT = "DEFAULT"
MAX_INTERPOLATION_DEPTH = 10

# EL can't subclass builtin exception types, so these are aliases
# rather than real Error/NoSectionError/... subclasses - still
# catchable via the matching builtin (`except KeyError:`/
# `except ValueError:`), which covers the common case.
Error = Exception
NoSectionError = KeyError
NoOptionError = KeyError
DuplicateSectionError = ValueError
DuplicateOptionError = ValueError
ParsingError = ValueError
MissingSectionHeaderError = ValueError
InterpolationError = ValueError
InterpolationMissingOptionError = ValueError
InterpolationSyntaxError = ValueError
InterpolationDepthError = ValueError

def parse(text):
    config = {}
    current = null
    lines = splitlines(text)
    i = 0
    while i < len(lines):
        s = strip(lines[i])
        if s == "":
            i = i + 1
            continue
        if s[0] == "#" or s[0] == ";":
            i = i + 1
            continue
        if s[0] == "[":
            end = find(s, "]")
            if end > 0:
                current = s[1:end]
                if not (current in config):
                    config[current] = {}
            i = i + 1
            continue
        eq = find(s, "=")
        if eq > 0:
            key = strip(s[0:eq])
            val = strip(s[eq + 1:])
            if current == null:
                if not ("DEFAULT" in config):
                    config["DEFAULT"] = {}
                config["DEFAULT"][key] = _coerce(val)
            else:
                config[current][key] = _coerce(val)
        i = i + 1
    return config

def _coerce(v):
    s = str(v)
    if s == "true" or s == "True" or s == "TRUE":
        return true
    if s == "false" or s == "False" or s == "FALSE":
        return false
    if isdigit(s):
        return int(s)
    return s

def get(config, section, key, default=null):
    if section in config and key in config[section]:
        return config[section][key]
    return default

def set(config, section, key, value):
    if not (section in config):
        config[section] = {}
    config[section][key] = value

def sections(config):
    r = []
    for k in config:
        r = append(r, k)
    return r

_BOOLEAN_STATES = {"1": true, "yes": true, "true": true, "on": true,
                    "0": false, "no": false, "false": false, "off": false}

class _SectionProxy:
    # Matches real Python's SectionProxy: indexing a ConfigParser by
    # section name returns this rather than the raw dict, so that
    # proxy["key"] goes through get()'s %(...)s interpolation and
    # [DEFAULT] fallback, instead of exposing the section's own
    # un-interpolated, DEFAULT-less storage directly.
    def __init__(parser, section):
        self._parser = parser
        self._section = section

    def __getitem__(key):
        return self._parser.get(self._section, key)

    def __setitem__(key, value):
        self._parser.set(self._section, key, value)

    def __contains__(key):
        return self._parser.has_option(self._section, key)

    def get(option, fallback=null):
        return self._parser.get(self._section, option, fallback)

    def keys():
        return self._parser.options(self._section)

    def items():
        return self._parser.items(self._section)

    def __iter__():
        return iter(self._parser.options(self._section))

class ConfigParser:
    # Minimal OOP wrapper matching real Python's configparser.ConfigParser
    # API, keeping values as plain strings (like real Python) rather
    # than this module's own parse()/_coerce() functional API, which
    # auto-converts to bool/int - get()/getint()/getboolean()/getfloat()
    # do that conversion on demand instead.
    def __init__():
        self._data = {}

    def read_string(text):
        current = null
        lines = text.splitlines()
        i = 0
        while i < len(lines):
            s = lines[i].strip()
            i = i + 1
            if s == "" or s[0] == "#" or s[0] == ";":
                continue
            if s[0] == "[":
                end = s.find("]")
                if end > 0:
                    current = s[1:end]
                    if current not in self._data:
                        self._data[current] = {}
                continue
            eq = s.find("=")
            if eq < 0:
                eq = s.find(":")
            if eq > 0 and current is not null:
                key = s[0:eq].strip()
                val = s[eq + 1:].strip()
                self._data[current][key] = val

    def read(filename):
        f = open(filename)
        try:
            self.read_string(f.read())
        finally:
            f.close()

    def sections():
        # Like real Python's ConfigParser.sections(): [DEFAULT] is a
        # special fallback section, not a regular one, so it's excluded
        # here even though it lives in self._data like any other section.
        result = []
        for k in self._data.keys():
            if k != DEFAULTSECT:
                result = append(result, k)
        return result

    def has_section(section):
        return section in self._data

    def add_section(section):
        if section in self._data:
            raise DuplicateSectionError(section)
        self._data[section] = {}

    def has_option(section, option):
        if section == DEFAULTSECT:
            return option in self._data.get(DEFAULTSECT, {})
        if section not in self._data:
            return false
        if option in self._data[section]:
            return true
        return option in self._data.get(DEFAULTSECT, {})

    def options(section):
        # Like real Python's ConfigParser.options(): a section's own
        # keys plus any [DEFAULT] keys it doesn't already override.
        if section not in self._data:
            raise NoSectionError(section)
        result = list(self._data[section].keys())
        defaults = self._data.get(DEFAULTSECT, {})
        for k in defaults:
            if k not in self._data[section]:
                result = append(result, k)
        return result

    def defaults():
        return self._data.get(DEFAULTSECT, {})

    def _raw_get(section, option):
        sect = self._data.get(section, {})
        if option in sect:
            return sect[option]
        defaults = self._data.get(DEFAULTSECT, {})
        if option in defaults:
            return defaults[option]
        return null

    def _interpolate(section, value, depth=0):
        # Minimal stand-in for real Python's BasicInterpolation:
        # %(name)s is substituted with that option's value, looked up
        # in the same section (falling back to [DEFAULT]), recursively
        # up to MAX_INTERPOLATION_DEPTH. %% escapes a literal '%'.
        if type(value) != "str" or "%" not in value:
            return value
        if depth >= MAX_INTERPOLATION_DEPTH:
            raise InterpolationDepthError(value)
        result = ""
        i = 0
        n = len(value)
        while i < n:
            ch = value[i]
            if ch == "%" and i + 1 < n and value[i + 1] == "%":
                result = result + "%"
                i = i + 2
            elif ch == "%" and i + 1 < n and value[i + 1] == "(":
                close = value.find(")", i + 2)
                if close < 0 or close + 1 >= n or value[close + 1] != "s":
                    raise InterpolationSyntaxError(value)
                ref_name = value[i + 2:close]
                ref_val = self._raw_get(section, ref_name)
                if ref_val is null:
                    raise InterpolationMissingOptionError(ref_name)
                result = result + self._interpolate(section, ref_val, depth + 1)
                i = close + 2
            else:
                result = result + ch
                i = i + 1
        return result

    def get(section, option, fallback=null):
        if section != DEFAULTSECT and section not in self._data:
            if fallback is not null:
                return fallback
            raise NoSectionError(section)
        raw = self._raw_get(section, option)
        if raw is not null:
            return self._interpolate(section, raw)
        if fallback is not null:
            return fallback
        raise NoOptionError(option, section)

    def items(section=null):
        if section is null:
            # Like real Python's ConfigParser.items() with no section:
            # returns (name, merged-dict) pairs for every section,
            # including DEFAULT itself, each merged with [DEFAULT]'s
            # own options - previously this returned only [DEFAULT]'s
            # own items, dropping every regular section entirely.
            result = []
            defaults = self._data.get(DEFAULTSECT, {})
            for s_name in self._data:
                merged = {}
                for k in defaults:
                    merged[k] = defaults[k]
                for k in self._data[s_name]:
                    merged[k] = self._data[s_name][k]
                result = append(result, (s_name, merged))
            return result
        if section not in self._data:
            raise NoSectionError(section)
        result = {}
        defaults = self._data.get(DEFAULTSECT, {})
        for k in defaults:
            result[k] = defaults[k]
        for k in self._data[section]:
            result[k] = self._data[section][k]
        return list(result.items())

    def remove_section(section):
        if section in self._data:
            del self._data[section]
            return true
        return false

    def remove_option(section, option):
        if section not in self._data:
            raise NoSectionError(section)
        if option in self._data[section]:
            del self._data[section][option]
            return true
        return false

    def getint(section, option, fallback=null):
        v = self.get(section, option, fallback)
        return int(v) if type(v) == "str" else v

    def getfloat(section, option, fallback=null):
        v = self.get(section, option, fallback)
        return float(v) if type(v) == "str" else v

    def getboolean(section, option, fallback=null):
        v = self.get(section, option, fallback)
        if type(v) != "str":
            return v
        key = v.lower()
        if key not in _BOOLEAN_STATES:
            raise ValueError("Not a boolean: " + v)
        return _BOOLEAN_STATES[key]

    def set(section, option, value):
        if section not in self._data:
            self._data[section] = {}
        self._data[section][option] = value

    def __getitem__(section):
        if section != DEFAULTSECT and section not in self._data:
            raise NoSectionError(section)
        return _SectionProxy(self, section)

    def __setitem__(section, mapping):
        self._data[section] = dict(mapping)

    def __contains__(section):
        return section in self._data

    def read_file(f, source=null):
        self.read_string(f.read())

    def write(fileobj, space_around_delimiters=true):
        delim = " = " if space_around_delimiters else "="
        # Real Python's ConfigParser.write() emits [DEFAULT] first (when
        # it has any items) before the regular sections - sections()
        # excludes DEFAULT (it's not a regular section), so it was never
        # written out here at all.
        defaults = self._data.get(DEFAULTSECT, {})
        if len(defaults) > 0:
            fileobj.write("[" + DEFAULTSECT + "]\n")
            for key in defaults:
                fileobj.write(key + delim + str(defaults[key]) + "\n")
            fileobj.write("\n")
        for section in self.sections():
            fileobj.write("[" + section + "]\n")
            for key in self._data[section]:
                fileobj.write(key + delim + str(self._data[section][key]) + "\n")
            fileobj.write("\n")

def stringify(config):
    lines = []
    for s_name in config:
        append(lines, "[" + s_name + "]")
        for k in config[s_name]:
            append(lines, k + "=" + str(config[s_name][k]))
        append(lines, "")
    return join("\n", lines)
