"""
EL ipaddress Standard Library Module

Thin FFI wrapper around Python's real ipaddress module.
"""

import ipaddress as _ipaddress_module


def ip_address(address):
    return _ipaddress_module.ip_address(address)


def ip_network(address, strict=True):
    return _ipaddress_module.ip_network(address, strict)


def ip_interface(address):
    return _ipaddress_module.ip_interface(address)


def IPv4Address(address):
    return _ipaddress_module.IPv4Address(address)


def IPv6Address(address):
    return _ipaddress_module.IPv6Address(address)


def IPv4Network(address, strict=True):
    return _ipaddress_module.IPv4Network(address, strict)


def IPv6Network(address, strict=True):
    return _ipaddress_module.IPv6Network(address, strict)


# Tagged with the real Python type each factory constructs, the same
# convention el/stdlib/datetime.py's date/datetime use - lets
# isinstance()/issubclass() see the real type through the wrapper
# instead of raising "arg 2 must be a class or tuple of classes", since
# each of these is a plain EL function factory, not the real type itself.
IPv4Address._python_type = _ipaddress_module.IPv4Address  # type: ignore[attr-defined]
IPv6Address._python_type = _ipaddress_module.IPv6Address  # type: ignore[attr-defined]
IPv4Network._python_type = _ipaddress_module.IPv4Network  # type: ignore[attr-defined]
IPv6Network._python_type = _ipaddress_module.IPv6Network  # type: ignore[attr-defined]


def summarize_address_range(first, last):
    return list(_ipaddress_module.summarize_address_range(first, last))


def collapse_addresses(addresses):
    return list(_ipaddress_module.collapse_addresses(addresses))


def v4_int_to_packed(address):
    return _ipaddress_module.v4_int_to_packed(address)


def v6_int_to_packed(address):
    return _ipaddress_module.v6_int_to_packed(address)


def get_mixed_type_key(obj):
    return _ipaddress_module.get_mixed_type_key(obj)


def IPv4Interface(address):
    return _ipaddress_module.IPv4Interface(address)


def IPv6Interface(address):
    return _ipaddress_module.IPv6Interface(address)


IPv4Interface._python_type = _ipaddress_module.IPv4Interface  # type: ignore[attr-defined]
IPv6Interface._python_type = _ipaddress_module.IPv6Interface  # type: ignore[attr-defined]


AddressValueError = _ipaddress_module.AddressValueError
NetmaskValueError = _ipaddress_module.NetmaskValueError
IPV4LENGTH = _ipaddress_module.IPV4LENGTH
IPV6LENGTH = _ipaddress_module.IPV6LENGTH


__all__ = [
    'ip_address', 'ip_network', 'ip_interface',
    'IPv4Address', 'IPv6Address', 'IPv4Network', 'IPv6Network',
    'IPv4Interface', 'IPv6Interface',
    'summarize_address_range', 'collapse_addresses',
    'v4_int_to_packed', 'v6_int_to_packed', 'get_mixed_type_key',
    'AddressValueError', 'NetmaskValueError', 'IPV4LENGTH', 'IPV6LENGTH',
]
