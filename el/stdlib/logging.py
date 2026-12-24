"""logging FFI wrapper for EL — simple structured logging."""
import logging as _logging
import sys as _sys


def _resolve_level(level):
    """Accept either a level name ('INFO') or the numeric constant
    (logging.INFO) - matching real Python's logging.basicConfig/
    Logger.setLevel, which take either form."""
    if isinstance(level, str):
        return getattr(_logging, level.upper(), _logging.INFO)
    return level


def basicConfig(level="INFO", format=None, filename=None):
    kwargs = {"level": _resolve_level(level)}
    if format:
        kwargs["format"] = format
    if filename:
        kwargs["filename"] = filename
    _logging.basicConfig(**kwargs)


def getLogger(name=None):
    return _logging.getLogger(name)


def debug(msg, *args):
    _logging.debug(msg, *args)


def info(msg, *args):
    _logging.info(msg, *args)


def warning(msg, *args):
    _logging.warning(msg, *args)


def error(msg, *args):
    _logging.error(msg, *args)


def critical(msg, *args):
    _logging.critical(msg, *args)


def logger_debug(logger, msg):
    logger.debug(msg)


def logger_info(logger, msg):
    logger.info(msg)


def logger_warning(logger, msg):
    logger.warning(msg)


def logger_error(logger, msg):
    logger.error(msg)


def logger_setLevel(logger, level):
    logger.setLevel(_resolve_level(level))


DEBUG = _logging.DEBUG
INFO = _logging.INFO
WARNING = _logging.WARNING
ERROR = _logging.ERROR
CRITICAL = _logging.CRITICAL
