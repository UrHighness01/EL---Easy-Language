"""
EL xml.dom.minidom Standard Library Module

Thin FFI wrapper around Python's real xml.dom.minidom, as its own
dotted submodule (`import xml.dom.minidom`), matching Python's real
package layout.
"""

import xml.dom.minidom as _minidom_module

Document = _minidom_module.Document
Element = _minidom_module.Element
Node = _minidom_module.Node
Text = _minidom_module.Text


def parse(source):
    return _minidom_module.parse(source)


def parseString(string):
    return _minidom_module.parseString(string)


def getDOMImplementation():
    return _minidom_module.getDOMImplementation()


__all__ = [
    'Document', 'Element', 'Node', 'Text',
    'parse', 'parseString', 'getDOMImplementation',
]
