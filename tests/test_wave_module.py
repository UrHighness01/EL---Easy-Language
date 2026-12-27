"""Regression test: wave module had no implementation at all
(neither pure nor FFI) - `import wave` failed with "Module not found"."""
from __future__ import annotations
import os
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_wave_write_and_read_roundtrip(tmp_path):
    wav_path = str(tmp_path / "test.wav")
    env = run(f"""
import wave

w = wave.open({wav_path!r}, "wb")
w.setnchannels(1)
w.setsampwidth(2)
w.setframerate(8000)
w.writeframes(b"\\x00\\x01\\x02\\x03")
w.close()

r = wave.open({wav_path!r}, "rb")
channels = r.getnchannels()
sampwidth = r.getsampwidth()
framerate = r.getframerate()
frames = r.readframes(2)
r.close()
""")
    assert env["channels"] == 1
    assert env["sampwidth"] == 2
    assert env["framerate"] == 8000
    assert env["frames"] == b"\x00\x01\x02\x03"
    assert os.path.exists(wav_path)


def test_wave_error_class_exists():
    env = run("""
import wave
r = wave.Error
""")
    assert env["r"] is not None
