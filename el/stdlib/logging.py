"""logging FFI wrapper for EL — simple structured logging."""
import logging as _logging
import sys as _sys


def basicConfig(level="INFO", format=None, filename=None):
    kwargs = {"level": getattr(_logging, level.upper(), _logging.INFO)}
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
    logger.setLevel(getattr(_logging, level.upper(), _logging.INFO))


DEBUG = _logging.DEBUG
INFO = _logging.INFO
WARNING = _logging.WARNING
ERROR = _logging.ERROR
CRITICAL = _logging.CRITICAL
