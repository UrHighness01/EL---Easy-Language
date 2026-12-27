"""
EL mailbox Standard Library Module

Thin FFI wrapper around Python's real mailbox module (reading/writing
mbox/Maildir/MH/Babyl/MMDF mailbox files). No EL-level identity
concerns apply here - every public class/function below operates on
plain file paths/strings/real email.message.Message objects, so a
direct re-export is safe.
"""

import mailbox as _mailbox_module

Mailbox = _mailbox_module.Mailbox
Maildir = _mailbox_module.Maildir
mbox = _mailbox_module.mbox
MH = _mailbox_module.MH
Babyl = _mailbox_module.Babyl
MMDF = _mailbox_module.MMDF

Message = _mailbox_module.Message
MaildirMessage = _mailbox_module.MaildirMessage
mboxMessage = _mailbox_module.mboxMessage
MHMessage = _mailbox_module.MHMessage
BabylMessage = _mailbox_module.BabylMessage
MMDFMessage = _mailbox_module.MMDFMessage

Error = _mailbox_module.Error
NoSuchMailboxError = _mailbox_module.NoSuchMailboxError
NotEmptyError = _mailbox_module.NotEmptyError
ExternalClashError = _mailbox_module.ExternalClashError
FormatError = _mailbox_module.FormatError

linesep = _mailbox_module.linesep


__all__ = [
    'Mailbox', 'Maildir', 'mbox', 'MH', 'Babyl', 'MMDF',
    'Message', 'MaildirMessage', 'mboxMessage', 'MHMessage',
    'BabylMessage', 'MMDFMessage',
    'Error', 'NoSuchMailboxError', 'NotEmptyError',
    'ExternalClashError', 'FormatError', 'linesep',
]
