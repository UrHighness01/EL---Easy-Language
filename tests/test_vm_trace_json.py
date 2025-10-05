import json
from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def _read_jsonl(p: Path):
    lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return [json.loads(ln) for ln in lines]


def test_trace_json_basic_non_verbose(tmp_path):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    chunk = _compile_src(src)
    out_file = tmp_path / "trace_basic.jsonl"
    vm = VM(
        trace=True,
        trace_verbose=False,
        trace_json=True,
        trace_src=True,
        trace_out=str(out_file),
    )
    res = vm.run(chunk)
    assert res == 3
    assert out_file.exists() and out_file.stat().st_size > 0
    recs = _read_jsonl(out_file)
    # Ensure at least a handful of instructions were traced
    assert len(recs) >= 3
    # Basic shape checks
    r0 = recs[0]
    assert isinstance(r0.get("ip"), int)
    assert isinstance(r0.get("op"), str)
    assert isinstance(r0.get("stack_size"), int)
    # loc key may or may not be present depending on compiler coverage
    if "loc" in r0:
        loc = r0["loc"]
        assert (loc is None) or (isinstance(loc, list) and len(loc) in (1, 2))


def test_trace_json_verbose_with_labels(tmp_path):
    # include a branch/loop to exercise label hints
    src = (
        "i = 0\n"
        "s = 0\n"
        "while i < 2:\n"
        "    s = s + i\n"
        "    i = i + 1\n"
        "return s\n"
    )
    chunk = _compile_src(src)
    out_file = tmp_path / "trace_verbose.jsonl"
    vm = VM(
        trace=True,
        trace_verbose=True,
        trace_json=True,
        trace_src=True,
        trace_labels=True,
        trace_out=str(out_file),
    )
    res = vm.run(chunk)
    assert res == 1
    recs = _read_jsonl(out_file)
    assert len(recs) >= 5
    r = recs[0]
    # Verbose mode includes stack (repr) and try_depth
    assert "stack" in r and isinstance(r["stack"], str)
    assert "try_depth" in r and isinstance(r["try_depth"], int)
    # label may appear on jump/handler targets; if present it should be int
    if "label" in r:
        assert isinstance(r["label"], int)


def test_trace_json_includes_fn_and_file_when_available(tmp_path):
    src = (
        "def add(a, b):\n"
        "  return a + b\n"
        "x = add(2, 3)\n"
        "return x\n"
    )
    chunk = _compile_src(src)
    # Best-effort: attach a pseudo name to top-level chunk for testing
    try:
        setattr(chunk, 'name', 'test_chunk.el')
    except Exception:
        pass
    out_file = tmp_path / "trace_fn_file.jsonl"
    vm = VM(
        trace=True,
        trace_verbose=True,
        trace_json=True,
        trace_src=False,
        trace_out=str(out_file),
    )
    res = vm.run(chunk)
    assert res == 5
    recs = _read_jsonl(out_file)
    # Look for any record with function metadata
    has_fn = any(isinstance(rec.get("fn"), str) for rec in recs)
    assert has_fn
    # File may or may not be present; if present it should be a string
    if any("file" in rec for rec in recs):
        for rec in recs:
            if "file" in rec:
                assert isinstance(rec["file"], (str, type(None)))


def test_trace_out_fallback_stdout_on_io_error(capsys, tmp_path):
    # Use a directory path as trace_out to force open() failure
    src = (
        "a = 1\n"
        "b = 2\n"
        "return a + b\n"
    )
    chunk = _compile_src(src)
    vm = VM(
        trace=True,
        trace_verbose=False,
        trace_json=True,
        trace_src=False,
        trace_out=str(tmp_path),  # directory, not a file
    )
    res = vm.run(chunk)
    assert res == 3
    # Should have fallen back to stdout; capture JSON lines
    out = capsys.readouterr().out
    lines = [ln for ln in out.splitlines() if ln.strip().startswith("{") and ln.strip().endswith("}")]
    assert len(lines) >= 1
    # Parse at least one JSON trace record
    obj = json.loads(lines[0])
    assert isinstance(obj.get("ip"), int) and isinstance(obj.get("op"), str)


def test_trace_json_verbose_repr_truncation(tmp_path):
    # Ensure that stack snapshot is truncated when trace_repr_limit is small
    src = (
        "xs = [1,2,3,4,5,6,7,8,9,10]\n"
        "ys = [i for i in xs]\n"  # exercise iteration too
        "return ys\n"
    )
    chunk = _compile_src(src)
    out_file = tmp_path / "trace_trunc.jsonl"
    vm = VM(
        trace=True,
        trace_verbose=True,
        trace_json=True,
        trace_src=False,
        trace_out=str(out_file),
        trace_repr_limit=10,
        trace_locals=True,
    )
    res = vm.run(chunk)
    assert isinstance(res, list)
    recs = _read_jsonl(out_file)
    # Look for any record where stack snapshot ends with ellipsis and within limit+3
    truncated = [r for r in recs if isinstance(r.get("stack"), str) and r["stack"].endswith("...")]
    assert truncated, "Expected at least one truncated stack snapshot"
    assert all(len(r["stack"]) <= 13 for r in truncated)  # 10 + len("...")


def test_trace_json_includes_session_metadata(tmp_path):
    src = (
        "a = 1\n"
        "b = 3\n"
        "return a * b\n"
    )
    chunk = _compile_src(src)
    out_file = tmp_path / "trace_meta.jsonl"
    vm = VM(
        trace=True,
        trace_verbose=False,
        trace_json=True,
        trace_src=False,
        trace_out=str(out_file),
    )
    res = vm.run(chunk)
    assert res == 3
    recs = _read_jsonl(out_file)
    assert recs and isinstance(recs[0], dict)
    r0 = recs[0]
    # Required session fields
    assert isinstance(r0.get("schema_version"), int)
    assert r0["schema_version"] >= 1
    assert isinstance(r0.get("run_id"), str) and len(r0["run_id"]) > 0
    assert isinstance(r0.get("ts_ns"), int) and r0["ts_ns"] >= 0
    # Monotonic non-decreasing ts_ns across records
    ts = [r.get("ts_ns") for r in recs if isinstance(r.get("ts_ns"), int)]
    assert ts and all(ts[i] <= ts[i+1] for i in range(len(ts)-1))


def test_trace_filter_op_and_ip_range(tmp_path):
    src = (
        "i = 0\n"
        "s = 0\n"
        "while i < 5:\n"
        "  s = s + i\n"
        "  i = i + 1\n"
        "return s\n"
    )
    chunk = _compile_src(src)
    out_all = tmp_path / "trace_all.jsonl"
    vm_all = VM(trace=True, trace_json=True, trace_out=str(out_all))
    vm_all.run(chunk)
    recs_all = _read_jsonl(out_all)
    # Now filter to only ADD ops within a plausible ip window
    out_f = tmp_path / "trace_filtered.jsonl"
    vm_f = VM(trace=True, trace_json=True, trace_out=str(out_f), trace_filter="op=ADD ip>=0 ip<=9999")
    vm_f.run(chunk)
    recs_f = _read_jsonl(out_f)
    assert len(recs_f) < len(recs_all)
    assert all(r.get("op") == "ADD" for r in recs_f)
    assert all(0 <= int(r.get("ip", -1)) <= 9999 for r in recs_f)
