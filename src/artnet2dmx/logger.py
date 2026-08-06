#!/usr/bin/env python3
"""Configurable logging handler with support for console, syslog, and rotating file output."""

__app__ = "loghandler"
__version__ = "1.1"
__date__ = "21.04.2026"
__author__ = "Markus Schiesser"
__contact__ = "M.Schiesser@gmail.com"

import logging
import logging.handlers

_FMT = "%(asctime)s %(name)s: %(levelname)s %(message)s"
_DATEFMT = "%b %e %H:%M:%S"
_MAX_LOG_BYTES = 10 * 1024 * 1024  # 10 MiB
_BACKUP_COUNT = 5


class loghandler:
    """Wrapper around Python's logging module providing simplified configuration.

    Supports three output modes:
      - PRINT: stream to stderr (default).
      - SYSLOG: forward to a remote syslog server.
      - LOGFILE: write to a rotating file.

    Args:
        name: Logger name used in the logging hierarchy.
    """

    def __init__(self, name: str | None = None) -> None:
        self._logger = logging.getLogger(name)
        self._logger.setLevel(logging.DEBUG)

    def level(self, level: str) -> bool:
        """Set the logging level.

        Args:
            level: One of 'DEBUG' or 'INFO'.

        Returns:
            True after applying the level.
        """
        if level == "INFO":
            self._logger.setLevel(logging.INFO)
        elif level == "DEBUG":
            self._logger.setLevel(logging.DEBUG)
        return True

    def handle(self, method: str = "PRINT", config: dict[str, str] | None = None) -> bool:
        """Attach a logging handler based on the specified method.

        Args:
            method: Handler type — 'PRINT', 'SYSLOG', or 'LOGFILE'.
            config: Optional dict with keys 'LOGSERVER' (for syslog host) or
                'LOGFILE' (for log file path).

        Returns:
            True after the handler is attached.
        """
        if config is None:
            config = {}

        if "SYSLOG" in method:
            host = config.get("LOGSERVER", "localhost")
            handler = logging.handlers.SysLogHandler(address=(host, 514), facility=19)
        elif "LOGFILE" in method:
            file = config.get("LOGFILE", "./logger.log")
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

    def get_logger(self) -> logging.Logger:
        """Return the underlying stdlib Logger instance."""
        return self._logger

    def debug(self, msg: str) -> None:
        """Log a message at DEBUG level."""
        self._logger.debug(msg)

    def info(self, msg: str) -> None:
        """Log a message at INFO level."""
        self._logger.info(msg)

    def warning(self, msg: str) -> None:
        """Log a message at WARNING level."""
        self._logger.warning(msg)

    def error(self, msg: str) -> None:
        """Log a message at ERROR level."""
        self._logger.error(msg)

    def critical(self, msg: str) -> None:
        """Log a message at CRITICAL level."""
        self._logger.critical(msg)
