import io
import sys
from el.vm import VM
from el.ir import Chunk, Op, Instr


def run_small_program(vm: VM):
    ch = Chunk(constants=[1, 2], code=[
        Instr(op=Op.CONST, arg=0, loc=None),
        Instr(op=Op.CONST, arg=1, loc=None),
        Instr(op=Op.ADD, arg=None, loc=None),
        Instr(op=Op.RETURN, arg=None, loc=None),
    ], nlocals=0)
    return vm.run(ch)


def test_profile_quiet_summary_suppresses_text_when_exporting(monkeypatch, tmp_path):
    buf = io.StringIO()
    monkeypatch.setattr(sys, 'stdout', buf)

    export_out = tmp_path / 'prof.json'
    vm = VM(profile=True, profile_export='collapsed', profile_export_out=str(export_out), profile_quiet_summary=True)
    run_small_program(vm)

    out = buf.getvalue()
    # Should not contain the human-readable header since quiet-summary is on and exporting
    assert '; VM profile:' not in out
    # But the export file should exist and be non-empty
    data = export_out.read_text(encoding='utf-8')
    assert ' ' in data or '\n' in data


def test_profile_without_quiet_still_prints_text_when_exporting(monkeypatch, tmp_path):
    buf = io.StringIO()
    monkeypatch.setattr(sys, 'stdout', buf)

    export_out = tmp_path / 'prof.json'
    vm = VM(profile=True, profile_export='collapsed', profile_export_out=str(export_out), profile_quiet_summary=False)
    run_small_program(vm)

    out = buf.getvalue()
    assert '; VM profile:' in out
    data = export_out.read_text(encoding='utf-8')
    assert ' ' in data or '\n' in data
