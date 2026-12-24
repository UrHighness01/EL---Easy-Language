"""
EL xml.etree.ElementTree Standard Library Module

Thin FFI wrapper around Python's real xml.etree.ElementTree, as its
own dotted submodule (`import xml.etree.ElementTree`), matching
Python's real package layout. el/pure_stdlib/xml.el is a separate,
flat, simplified top-level `xml` module - this submodule doesn't
change or shadow it.
"""

import xml.etree.ElementTree as _ET_module

Element = _ET_module.Element
SubElement = _ET_module.SubElement
ElementTree = _ET_module.ElementTree
ParseError = _ET_module.ParseError


def fromstring(text):
    return _ET_module.fromstring(text)


def tostring(element, encoding=None, method="xml"):
    if encoding is None:
        return _ET_module.tostring(element, method=method)
    return _ET_module.tostring(element, encoding=encoding, method=method)


def parse(source):
    return _ET_module.parse(source)


def dump(elem):
    return _ET_module.dump(elem)


def indent(tree, space="  ", level=0):
    return _ET_module.indent(tree, space=space, level=level)


__all__ = [
    'Element', 'SubElement', 'ElementTree', 'ParseError',
    'fromstring', 'tostring', 'parse', 'dump', 'indent',
]
