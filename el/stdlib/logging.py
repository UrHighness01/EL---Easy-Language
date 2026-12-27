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
NOTSET = _logging.NOTSET
WARN = _logging.WARN
FATAL = _logging.FATAL

Handler = _logging.Handler
StreamHandler = _logging.StreamHandler
FileHandler = _logging.FileHandler
NullHandler = _logging.NullHandler
Formatter = _logging.Formatter
Filter = _logging.Filter
Filterer = _logging.Filterer
LogRecord = _logging.LogRecord
Logger = _logging.Logger
LoggerAdapter = _logging.LoggerAdapter
Manager = _logging.Manager
RootLogger = _logging.RootLogger
PlaceHolder = _logging.PlaceHolder
BufferingFormatter = _logging.BufferingFormatter
root = _logging.root

BASIC_FORMAT = _logging.BASIC_FORMAT


def addLevelName(level, levelName):
    _logging.addLevelName(level, levelName)


def getLevelName(level):
    return _logging.getLevelName(level)


def disable(level=_logging.CRITICAL):
    _logging.disable(level)


def shutdown(handlerList=None):
    if handlerList is None:
        _logging.shutdown()
    else:
        _logging.shutdown(handlerList)


def exception(msg, *args, **kwargs):
    _logging.exception(msg, *args, **kwargs)


def log(level, msg, *args):
    _logging.log(level, msg, *args)


def warn(msg, *args):
    _logging.warning(msg, *args)


def fatal(msg, *args):
    _logging.critical(msg, *args)


def setLoggerClass(klass):
    _logging.setLoggerClass(klass)


def getLoggerClass():
    return _logging.getLoggerClass()


def captureWarnings(capture):
    _logging.captureWarnings(capture)


if hasattr(_logging, 'getLevelNamesMapping'):
    def getLevelNamesMapping():
        return _logging.getLevelNamesMapping()

if hasattr(_logging, 'getHandlerByName'):
    def getHandlerByName(name):
        return _logging.getHandlerByName(name)

if hasattr(_logging, 'getHandlerNames'):
    def getHandlerNames():
        return _logging.getHandlerNames()
