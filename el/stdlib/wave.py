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
WAVE_FORMAT_EXTENSIBLE = _wave_module.WAVE_FORMAT_EXTENSIBLE
KSDATAFORMAT_SUBTYPE_PCM = _wave_module.KSDATAFORMAT_SUBTYPE_PCM


__all__ = [
    'open', 'Wave_read', 'Wave_write', 'Error',
    'WAVE_FORMAT_PCM', 'WAVE_FORMAT_EXTENSIBLE', 'KSDATAFORMAT_SUBTYPE_PCM',
]
