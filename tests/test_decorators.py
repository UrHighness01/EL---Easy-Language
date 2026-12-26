"""
Tests for Python decorator support: @property, @staticmethod, @classmethod
"""
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, RuntimeErrorEL


def run(code: str):
    """Helper to run EL code and return the interpreter"""
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_property_basic_getter():
    """Test basic property getter."""
    code = """
class Circle:
    def __init__(radius):
        self.radius = radius

    @property
    def area():
        return 3.14159 * self.radius * self.radius

c = Circle(5)
result = c.area
"""
    interp = run(code)
    result = interp.env.get('result')
    assert abs(result - 78.53975) < 0.001


def test_property_getter_and_setter():
    """Test property with both getter and setter."""
    code = """
class Temperature:
    def __init__(celsius):
        self._celsius = celsius

    @property
    def celsius():
        return self._celsius

    @celsius.setter
    def celsius(value):
        self._celsius = value

t = Temperature(25)
initial = t.celsius
t.celsius = 30
updated = t.celsius
"""
    interp = run(code)
    assert interp.env.get('initial') == 25
    assert interp.env.get('updated') == 30


def test_property_no_setter_error():
    """Test that setting a read-only property raises an error."""
    code = """
class ReadOnly:
    def __init__(value):
        self._value = value

    @property
    def value():
        return self._value

obj = ReadOnly(42)
obj.value = 100
"""
    with pytest.raises(RuntimeErrorEL, match="property 'value' has no setter"):
        run(code)


def test_property_computed_value():
    """Test property that computes a value from other attributes."""
    code = """
class Rectangle:
    def __init__(width, height):
        self.width = width
        self.height = height

    @property
    def area():
        return self.width * self.height

    @property
    def perimeter():
        return 2 * (self.width + self.height)

rect = Rectangle(10, 5)
a = rect.area
p = rect.perimeter
"""
    interp = run(code)
    assert interp.env.get('a') == 50
    assert interp.env.get('p') == 30


def test_staticmethod_basic():
    """Test basic staticmethod."""
    code = """
class Math:
    @staticmethod
    def add(a, b):
        return a + b

    @staticmethod
    def multiply(a, b):
        return a * b

result1 = Math.add(3, 4)
result2 = Math.multiply(5, 6)
"""
    interp = run(code)
    assert interp.env.get('result1') == 7
    assert interp.env.get('result2') == 30


def test_staticmethod_called_on_instance():
    """Test that staticmethod can be called on instance."""
    code = """
class Util:
    @staticmethod
    def greet(name):
        return "Hello, " + name

result1 = Util.greet("World")
u = Util()
result2 = u.greet("Instance")
"""
    interp = run(code)
    assert interp.env.get('result1') == "Hello, World"
    assert interp.env.get('result2') == "Hello, Instance"


def test_staticmethod_no_self():
    """Test that staticmethod doesn't receive self."""
    code = """
class Counter:
    count = 0

    @staticmethod
    def increment():
        return 1

result = Counter.increment()
"""
    interp = run(code)
    assert interp.env.get('result') == 1


def test_classmethod_basic():
    """Test basic classmethod."""
    code = """
class Factory:
    type_name = "Widget"

    @classmethod
    def create(count):
        return cls.type_name + " x" + str(count)

result = Factory.create(5)
"""
    interp = run(code)
    assert interp.env.get('result') == "Widget x5"


def test_classmethod_called_on_instance():
    """Test that classmethod works when called on instance."""
    code = """
class Product:
    category = "Electronics"

    @classmethod
    def get_category():
        return cls.category

result1 = Product.get_category()
p = Product()
result2 = p.get_category()
"""
    interp = run(code)
    assert interp.env.get('result1') == "Electronics"
    assert interp.env.get('result2') == "Electronics"


def test_classmethod_alternative_constructor():
    """Test classmethod as alternative constructor pattern."""
    code = """
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

    @classmethod
    def origin():
        return cls(0, 0)

    @classmethod
    def from_tuple(t):
        return cls(t[0], t[1])

p1 = Point.origin()
p2 = Point.from_tuple([10, 20])
result1 = [p1.x, p1.y]
result2 = [p2.x, p2.y]
"""
    interp = run(code)
    assert interp.env.get('result1') == [0, 0]
    assert interp.env.get('result2') == [10, 20]


def test_mixed_decorators():
    """Test class with mix of regular, static, and class methods."""
    code = """
class MyClass:
    class_var = "shared"

    def __init__(value):
        self.value = value

    def instance_method():
        return self.value

    @staticmethod
    def static_method(x):
        return x * 2

    @classmethod
    def class_method():
        return cls.class_var

obj = MyClass(42)
r1 = obj.instance_method()
r2 = MyClass.static_method(10)
r3 = obj.static_method(10)
r4 = MyClass.class_method()
r5 = obj.class_method()
"""
    interp = run(code)
    assert interp.env.get('r1') == 42
    assert interp.env.get('r2') == 20
    assert interp.env.get('r3') == 20
    assert interp.env.get('r4') == "shared"
    assert interp.env.get('r5') == "shared"


def test_property_with_inheritance():
    """Test property inheritance."""
    code = """
class Base:
    def __init__(value):
        self._value = value

    @property
    def value():
        return self._value

    @value.setter
    def value(v):
        self._value = v

class Derived(Base):
    pass

d = Derived(100)
initial = d.value
d.value = 200
updated = d.value
"""
    interp = run(code)
    assert interp.env.get('initial') == 100
    assert interp.env.get('updated') == 200


def test_classmethod_inheritance():
    """Test classmethod with inheritance."""
    code = """
class Animal:
    species = "Unknown"

    @classmethod
    def get_species():
        return cls.species

class Dog(Animal):
    species = "Canis familiaris"

r1 = Animal.get_species()
r2 = Dog.get_species()
"""
    interp = run(code)
    assert interp.env.get('r1') == "Unknown"
    assert interp.env.get('r2') == "Canis familiaris"


def test_property_caching_pattern():
    """Test property used for lazy computation/caching."""
    code = """
class Expensive:
    def __init__(n):
        self.n = n
        self._cached = null

    @property
    def computed():
        if self._cached == null:
            self._cached = self.n * self.n
        return self._cached

obj = Expensive(7)
result1 = obj.computed
result2 = obj.computed
"""
    interp = run(code)
    assert interp.env.get('result1') == 49
    assert interp.env.get('result2') == 49


def test_staticmethod_with_args():
    """Test staticmethod with multiple arguments."""
    code = """
class StringUtil:
    @staticmethod
    def concat(a, b, c):
        return a + b + c

    @staticmethod
    def repeat(s, n):
        result = ""
        i = 0
        while i < n:
            result = result + s
            i = i + 1
        return result

r1 = StringUtil.concat("Hello", " ", "World")
r2 = StringUtil.repeat("ab", 3)
"""
    interp = run(code)
    assert interp.env.get('r1') == "Hello World"
    assert interp.env.get('r2') == "ababab"


def test_classmethod_with_args():
    """Test classmethod with additional arguments."""
    code = """
class Builder:
    prefix = "Item"

    @classmethod
    def build(name, count):
        return cls.prefix + "-" + name + "-" + str(count)

result = Builder.build("Widget", 42)
"""
    interp = run(code)
    assert interp.env.get('result') == "Item-Widget-42"


def test_property_deletion_not_implemented():
    """Test that property deletion is not yet implemented."""
    # For now, we're only implementing getter and setter, not deleter
    # This test documents the current limitation
    code = """
class HasProperty:
    def __init__(value):
        self._value = value

    @property
    def value():
        return self._value

obj = HasProperty(10)
result = obj.value
"""
    interp = run(code)
    assert interp.env.get('result') == 10


def test_multiple_properties():
    """Test class with multiple properties."""
    code = """
class Person:
    def __init__(first, last):
        self.first_name = first
        self.last_name = last

    @property
    def full_name():
        return self.first_name + " " + self.last_name

    @property
    def initials():
        return self.first_name[0] + self.last_name[0]

p = Person("John", "Doe")
fn = p.full_name
init = p.initials
"""
    interp = run(code)
    assert interp.env.get('fn') == "John Doe"
    assert interp.env.get('init') == "JD"


def test_setting_readonly_property_raises_catchable_attribute_error():
    code = """
class Temp:
    def __init__(c):
        self._c = c
    @property
    def f():
        return self._c * 9 / 5 + 32

t = Temp(0)
caught = false
try:
    t.f = 100
except AttributeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_property_getter_decorator():
    code = """
class C:
    def __init__(v):
        self._v = v
    @property
    def val():
        return self._v
    @val.getter
    def val():
        return self._v * 2
c = C(5)
r = c.val
"""
    interp = run(code)
    assert interp.env.get('r') == 10


def test_property_deleter_decorator_and_del_dispatch():
    code = """
events = []
class Rect:
    def __init__(w, h):
        self.w = w
        self.h = h
    @property
    def area():
        return self.w * self.h
    @area.deleter
    def area():
        events.append("deleted")
r = Rect(2, 3)
val = r.area
del r.area
"""
    interp = run(code)
    assert interp.env.get('val') == 6
    assert interp.env.get('events') == ["deleted"]


def test_property_deleter_missing_raises_catchable_attribute_error():
    code = """
class C:
    @property
    def val():
        return 1
c = C()
caught = false
try:
    del c.val
except AttributeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_bound_native_method_as_decorator():
    """A raw native Python callable (e.g. list.append bound via
    `registry.append`) used directly as `@registry.append` must be
    called as a plain `decorator(target)`, not via EL's own
    (interp, args) convention - it previously crashed with
    'list.append() takes exactly one argument (2 given)'."""
    code = """
registry = []

@registry.append
def noop():
    pass
"""
    interp = run(code)
    registry = interp.env.get('registry')
    assert len(registry) == 1
