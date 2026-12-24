"""Regression tests for two related gaps found probing XML support:

1. `import xml.etree.ElementTree` raised "Module not found" - only the
   flat, simplified, bespoke `xml` module (el/pure_stdlib/xml.el)
   existed; Python's real dotted package layout
   (xml.etree.ElementTree) didn't. Added it as its own FFI submodule,
   alongside (not replacing) the existing flat xml module.

2. `child.text = "hello"` (assigning an attribute on a PythonObject-
   wrapped value, such as an xml.etree Element) raised "Cannot set
   attribute on non-object" - _assign_attr handled ELInstance/ELClass/
   dict/Function targets but never PythonObject, even though
   PythonObject.set_attr already existed and is used by its own
   get_attr-based read path.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_xml_etree_fromstring_and_find():
    interp = run_code("""
import xml.etree.ElementTree as ET
root = ET.fromstring("<root><child>text</child></root>")
r = root.find("child").text
""")
    assert interp.env.get("r") == "text"


def test_xml_etree_setattr_on_element():
    interp = run_code("""
import xml.etree.ElementTree as ET
root = ET.Element("root")
child = ET.SubElement(root, "child")
child.text = "hello"
r = ET.tostring(root).decode()
""")
    assert interp.env.get("r") == "<root><child>hello</child></root>"


def test_flat_xml_module_still_works_alongside_etree_submodule():
    interp = run_code("""
import xml
e = xml.element("root")
r = xml.tostring(e)
""")
    assert interp.env.get("r") == "<root />"
