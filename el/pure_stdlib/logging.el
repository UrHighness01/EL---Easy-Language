# Pure EL Logging Module
# Structured logging without Python FFI
#
# API (mirrors stdlib/logging.py):
#   logging.DEBUG / INFO / WARNING / ERROR / CRITICAL
#   logging.basicConfig(level, format, filename) -> null
#   logging.getLogger(name) -> logger dict
#   logging.debug(msg) / info(msg) / warning(msg) / error(msg) / critical(msg)
#   logging.logger_debug(logger, msg) / logger_info / logger_warning / logger_error / logger_critical
#   logging.logger_setLevel(logger, level_str)
#   logging.getLogRecords() -> list of record dicts
#   logging.clearLogRecords() -> null

from text import join

DEBUG = 10
INFO = 20
WARNING = 30
ERROR = 40
CRITICAL = 50

_loggers = {}
_log_records = []
_root_level = DEBUG
_root_format = "%(levelname)s:%(name)s:%(message)s"
_root_filename = null

def _level_name(level):
    if level <= DEBUG:
        return "DEBUG"
    if level <= INFO:
        return "INFO"
    if level <= WARNING:
        return "WARNING"
    if level <= ERROR:
        return "ERROR"
    return "CRITICAL"

def _numeric_level(level_str):
    if level_str == null or level_str == "DEBUG" or level_str == "NOTSET":
        return DEBUG
    if level_str == "INFO":
        return INFO
    if level_str == "WARNING":
        return WARNING
    if level_str == "ERROR":
        return ERROR
    if level_str == "CRITICAL":
        return CRITICAL
    return DEBUG

def basicConfig(level=null, format=null, filename=null):
    global _root_level
    global _root_format
    global _root_filename
    _root_level = _numeric_level(level)
    if format != null:
        _root_format = str(format)
    _root_filename = filename

def getLogger(name):
    if name == null:
        name = "root"
    name = str(name)
    if name in _loggers:
        return _loggers[name]
    logger = {}
    logger["name"] = name
    logger["level"] = _root_level
    logger["effective_level"] = _root_level
    logger["parent"] = null
    logger["name_str"] = name
    _loggers[name] = logger
    return logger

def _emit_record(record):
    append(_log_records, record)

def _emit_level(level, name, msg):
    record = {}
    record["levelname"] = _level_name(level)
    record["levelno"] = level
    record["name"] = name
    record["message"] = str(msg)
    record["msg"] = str(msg)
    _emit_record(record)

def _log(level, name, msg):
    if level < _root_level:
        return
    _emit_level(level, name, msg)

def _log_via_logger(logger, level, msg):
    logger_level = logger["level"]
    if level >= logger_level:
        _emit_level(level, logger["name_str"], msg)

def debug(msg):
    _log(DEBUG, "root", msg)

def info(msg):
    _log(INFO, "root", msg)

def warning(msg):
    _log(WARNING, "root", msg)

def error(msg):
    _log(ERROR, "root", msg)

def critical(msg):
    _log(CRITICAL, "root", msg)

def logger_debug(logger, msg):
    _log_via_logger(logger, DEBUG, msg)

def logger_info(logger, msg):
    _log_via_logger(logger, INFO, msg)

def logger_warning(logger, msg):
    _log_via_logger(logger, WARNING, msg)

def logger_error(logger, msg):
    _log_via_logger(logger, ERROR, msg)

def logger_critical(logger, msg):
    _log_via_logger(logger, CRITICAL, msg)

def logger_setLevel(logger, level_str):
    logger["level"] = _numeric_level(level_str)

def getLogRecords():
    return _log_records

def clearLogRecords():
    global _log_records
    _log_records = []
