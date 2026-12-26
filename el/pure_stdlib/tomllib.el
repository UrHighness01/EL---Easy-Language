# Pure EL tomllib - real Python's read-only stdlib TOML module (3.11+),
# a thin alias over this project's own toml.el parser (tomllib itself
# has no dumps()/write support in real Python either).

import toml

def load(fp):
    return toml.loads(fp.read())

def loads(s):
    return toml.loads(s)

__all__ = ['load', 'loads']
