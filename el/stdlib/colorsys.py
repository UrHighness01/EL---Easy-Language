"""
EL colorsys Standard Library Module

Thin FFI wrapper around Python's real colorsys module: conversions
between RGB and YIQ/HLS/HSV color systems.
"""

import colorsys as _colorsys_module

ONE_THIRD = _colorsys_module.ONE_THIRD
ONE_SIXTH = _colorsys_module.ONE_SIXTH
TWO_THIRD = _colorsys_module.TWO_THIRD


def rgb_to_yiq(r, g, b):
    return _colorsys_module.rgb_to_yiq(r, g, b)


def yiq_to_rgb(y, i, q):
    return _colorsys_module.yiq_to_rgb(y, i, q)


def rgb_to_hls(r, g, b):
    return _colorsys_module.rgb_to_hls(r, g, b)


def hls_to_rgb(h, l, s):
    return _colorsys_module.hls_to_rgb(h, l, s)


def rgb_to_hsv(r, g, b):
    return _colorsys_module.rgb_to_hsv(r, g, b)


def hsv_to_rgb(h, s, v):
    return _colorsys_module.hsv_to_rgb(h, s, v)


__all__ = [
    'ONE_THIRD', 'ONE_SIXTH', 'TWO_THIRD',
    'rgb_to_yiq', 'yiq_to_rgb', 'rgb_to_hls', 'hls_to_rgb',
    'rgb_to_hsv', 'hsv_to_rgb',
]
