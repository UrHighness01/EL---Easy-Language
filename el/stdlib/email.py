"""
EL email Standard Library Module

Thin FFI wrapper around Python's real email package: message
parsing/generation plus header access. Picks a useful subset of the
real API (Message/Parser/message_from_* entry points) rather than
100% coverage of every submodule (policy/contentmanager/etc.).
"""

import email as _email_module
import email.message as _email_message
import email.parser as _email_parser
import email.generator as _email_generator
import email.utils as _email_utils


Message = _email_message.Message
EmailMessage = _email_message.EmailMessage
Parser = _email_parser.Parser
BytesParser = _email_parser.BytesParser
Generator = _email_generator.Generator
BytesGenerator = _email_generator.BytesGenerator


def message_from_string(s, *args, **kws):
    return _email_module.message_from_string(s, *args, **kws)


def message_from_bytes(s, *args, **kws):
    return _email_module.message_from_bytes(s, *args, **kws)


def message_from_file(fp, *args, **kws):
    return _email_module.message_from_file(fp, *args, **kws)


def message_from_binary_file(fp, *args, **kws):
    return _email_module.message_from_binary_file(fp, *args, **kws)


def parseaddr(addr):
    return _email_utils.parseaddr(addr)


def formataddr(pair):
    return _email_utils.formataddr(pair)


def formatdate(timeval=None, localtime=False, usegmt=False):
    return _email_utils.formatdate(timeval=timeval, localtime=localtime, usegmt=usegmt)


__all__ = [
    'Message', 'EmailMessage', 'Parser', 'BytesParser', 'Generator', 'BytesGenerator',
    'message_from_string', 'message_from_bytes', 'message_from_file', 'message_from_binary_file',
    'parseaddr', 'formataddr', 'formatdate',
]
