"""Regression test: mailbox module had no implementation at all
(neither pure nor FFI) - `import mailbox` failed with "Module 'mailbox'
not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_mbox_add_and_read_roundtrip(tmp_path):
    path = str(tmp_path / "test.mbox")
    env = run(f"""
import mailbox
box = mailbox.mbox({path!r})
box.lock()
msg = mailbox.mboxMessage()
msg.set_payload("hello world")
msg["Subject"] = "Test"
key = box.add(msg)
box.flush()
fetched = box[key]
r = fetched.get_payload()
subject = fetched["Subject"]
box.close()
""")
    assert env["r"].strip() == "hello world"
    assert env["subject"] == "Test"


def test_mailbox_error_classes_present(tmp_path):
    env = run("""
import mailbox
r1 = mailbox.Error
r2 = mailbox.NoSuchMailboxError
r3 = mailbox.NotEmptyError
""")
    assert env["r1"] is not None
    assert env["r2"] is not None
    assert env["r3"] is not None


def test_maildir_add_and_read(tmp_path):
    path = str(tmp_path / "maildir")
    env = run(f"""
import mailbox
box = mailbox.Maildir({path!r}, create=true)
msg = mailbox.MaildirMessage()
msg.set_payload("maildir body")
key = box.add(msg)
fetched = box[key]
r = fetched.get_payload()
box.close()
""")
    assert env["r"] == "maildir body"
