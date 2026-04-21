#!/usr/bin/env python3

__app__ = "loghandler"
__VERSION__ = "1.1"
__DATE__ = "21.04.2026"
__author__ = "Markus Schiesser"
__contact__ = "M.Schiesser@gmail.com"


import logging
import logging.handlers

_FMT = '%(asctime)s %(name)s: %(levelname)s %(message)s'
_DATEFMT = '%b %e %H:%M:%S'
_MAX_LOG_BYTES = 10 * 1024 * 1024
_BACKUP_COUNT = 5


class loghandler:

    def __init__(self, name=None):
        self._logger = logging.getLogger(name)
        self._logger.setLevel(logging.DEBUG)

    def level(self, level):
        if level == 'INFO':
            self._logger.setLevel(logging.INFO)
        elif level == 'DEBUG':
            self._logger.setLevel(logging.DEBUG)
        return True

    def handle(self, method='PRINT', config=None):
        if config is None:
            config = {}

        if 'SYSLOG' in method:
            host = config.get('LOGSERVER', 'localhost')
            handler = logging.handlers.SysLogHandler(address=(host, 514), facility=19)
        elif 'LOGFILE' in method:
            file = config.get('LOGFILE', './logger.log')
            handler = logging.handlers.RotatingFileHandler(
                file,
                maxBytes=_MAX_LOG_BYTES,
                backupCount=_BACKUP_COUNT,
            )
        else:
            handler = logging.StreamHandler()

        handler.setFormatter(logging.Formatter(_FMT, _DATEFMT))
        self._logger.addHandler(handler)
        return True

    def get_logger(self):
        return self._logger

    def debug(self, msg):
        self._logger.debug(msg)

    def info(self, msg):
        self._logger.info(msg)

    def warning(self, msg):
        self._logger.warning(msg)

    def error(self, msg):
        self._logger.error(msg)

    def critical(self, msg):
        self._logger.critical(msg)

