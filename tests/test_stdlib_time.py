"""Tests for time stdlib module."""
from __future__ import annotations
import time as _time
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_time_returns_float():
    env = run("""
import time
t = time.time()
""")
    assert isinstance(env["t"], float)
    assert env["t"] > 0


def test_sleep_advances_time():
    env = run("""
import time
t1 = time.time()
time.sleep(0.05)
t2 = time.time()
diff = t2 - t1
""")
    assert env["diff"] >= 0.04


def test_now_same_as_time():
    env = run("""
import time
t1 = time.time()
t2 = time.now()
diff = t2 - t1
""")
    assert abs(env["diff"]) < 0.1


def test_perf_counter():
    env = run("""
import time
t1 = time.perf_counter()
time.sleep(0.01)
t2 = time.perf_counter()
diff = t2 - t1
""")
    assert env["diff"] > 0


def test_monotonic():
    env = run("""
import time
t1 = time.monotonic()
time.sleep(0.01)
t2 = time.monotonic()
increasing = t2 > t1
""")
    assert env["increasing"] is True


def test_ns_and_cpu_time_and_string_time_fns():
    """time_ns/monotonic_ns/perf_counter_ns/process_time[_ns]/
    thread_time[_ns]/asctime/ctime were missing from the EL time module."""
    env = run("""
import time
tns = time.time_ns()
mns = time.monotonic_ns()
pns = time.perf_counter_ns()
pt = time.process_time()
ptns = time.process_time_ns()
tt = time.thread_time()
ttns = time.thread_time_ns()
asc = time.asctime(time.gmtime(0))
ct = time.ctime(0)
""")
    assert isinstance(env["tns"], int) and env["tns"] > 0
    assert isinstance(env["mns"], int) and isinstance(env["pns"], int)
    assert env["pt"] >= 0 and env["ptns"] >= 0
    assert env["tt"] >= 0 and env["ttns"] >= 0
    assert env["asc"] == _time.asctime(_time.gmtime(0))
    assert env["ct"] == _time.ctime(0)


def test_clock_functions_and_tz_constants():
    """time.get_clock_info/clock_gettime/clock_getres/clock_gettime_ns/
    tzset and the altzone/daylight/tzname/struct_time/CLOCK_* constants
    were missing from the EL time module."""
    env = run("""
import time
ci = time.get_clock_info("monotonic")
t = time.clock_gettime(time.CLOCK_MONOTONIC)
tns = time.clock_gettime_ns(time.CLOCK_MONOTONIC)
res = time.clock_getres(time.CLOCK_MONOTONIC)
tz = time.tzname
dl = time.daylight
az = time.altzone
time.tzset()
""")
    assert env["t"] >= 0
    assert env["tns"] >= 0
    assert env["res"] >= 0
    assert isinstance(env["tz"], list)
    assert isinstance(env["dl"], int)
    assert isinstance(env["az"], int)
