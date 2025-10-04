class ELError(Exception):
    """Base class for EL errors."""


class ELParseError(ELError):
    pass


class ELLexError(ELError):
    pass


class ELRuntimeError(ELError):
    pass
