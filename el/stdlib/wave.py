"""
EL wave Standard Library Module

Thin FFI wrapper around Python's real wave module (reading/writing
WAV audio files). Binary audio data has no EL-level identity concerns
the way pickling an ELInstance does, so a direct re-export is safe.
"""

import wave as _wave_module


def open(f, mode=None):
    return _wave_module.open(f, mode)


Wave_read = _wave_module.Wave_read
Wave_write = _wave_module.Wave_write
Error = _wave_module.Error
WAVE_FORMAT_PCM = _wave_module.WAVE_FORMAT_PCM


__all__ = [
    'open', 'Wave_read', 'Wave_write', 'Error', 'WAVE_FORMAT_PCM',
]

# WAVE_FORMAT_EXTENSIBLE/KSDATAFORMAT_SUBTYPE_PCM were added in
# Python 3.12; guard both their assignment and their __all__ listing
# (load_module() getattr's every name in __all__ unconditionally, so
# listing a conditionally-defined name unconditionally still breaks
# on an older Python even if the assignment itself is guarded).
if hasattr(_wave_module, 'WAVE_FORMAT_EXTENSIBLE'):
    WAVE_FORMAT_EXTENSIBLE = _wave_module.WAVE_FORMAT_EXTENSIBLE
    __all__.append('WAVE_FORMAT_EXTENSIBLE')
if hasattr(_wave_module, 'KSDATAFORMAT_SUBTYPE_PCM'):
    KSDATAFORMAT_SUBTYPE_PCM = _wave_module.KSDATAFORMAT_SUBTYPE_PCM
    __all__.append('KSDATAFORMAT_SUBTYPE_PCM')
