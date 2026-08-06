"""Tests for src.artnet2dmx.logger module."""

import logging
import logging.handlers
import tempfile
import os

import pytest

from src.artnet2dmx.logger import loghandler


@pytest.mark.unit
class TestLoghandlerInit:
    """Test loghandler instantiation."""

    def test_creates_named_logger(self):
        lh = loghandler("TEST_LOGGER")
        logger = lh.get_logger()
        assert logger.name == "TEST_LOGGER"

    def test_default_level_is_debug(self):
        lh = loghandler("TEST_DEBUG")
        assert lh.get_logger().level == logging.DEBUG

    def test_none_name_returns_root_logger(self):
        lh = loghandler(None)
        assert lh.get_logger() == logging.getLogger(None)


@pytest.mark.unit
class TestLoghandlerLevel:
    """Test level setting."""

    def test_set_info_level(self):
        lh = loghandler("LEVEL_INFO")
        result = lh.level("INFO")
        assert result is True
        assert lh.get_logger().level == logging.INFO

    def test_set_debug_level(self):
        lh = loghandler("LEVEL_DEBUG")
        lh.level("INFO")  # change away from DEBUG first
        result = lh.level("DEBUG")
        assert result is True
        assert lh.get_logger().level == logging.DEBUG

    def test_unknown_level_keeps_current(self):
        lh = loghandler("LEVEL_UNKNOWN")
        lh.level("INFO")
        lh.level("BOGUS")
        # Should remain INFO since BOGUS doesn't match any branch
        assert lh.get_logger().level == logging.INFO


@pytest.mark.unit
class TestLoghandlerHandle:
    """Test handler attachment for different modes."""

    def test_print_mode_adds_stream_handler(self):
        lh = loghandler("HANDLE_PRINT")
        result = lh.handle("PRINT")
        assert result is True
        handlers = lh.get_logger().handlers
        assert any(isinstance(h, logging.StreamHandler) for h in handlers)

    def test_logfile_mode_adds_rotating_handler(self):
        with tempfile.NamedTemporaryFile(suffix=".log", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            lh = loghandler("HANDLE_LOGFILE")
            result = lh.handle("LOGFILE", {"LOGFILE": tmp_path})
            assert result is True
            handlers = lh.get_logger().handlers
            rotating = [h for h in handlers if isinstance(h, logging.handlers.RotatingFileHandler)]
            assert len(rotating) == 1
            assert rotating[0].baseFilename == os.path.abspath(tmp_path)
        finally:
            # Clean up handler before removing file
            for h in lh.get_logger().handlers[:]:
                h.close()
                lh.get_logger().removeHandler(h)
            os.unlink(tmp_path)

    def test_default_config_is_empty_dict(self):
        lh = loghandler("HANDLE_DEFAULT")
        # Should not raise even with config=None
        lh.handle("PRINT", None)
        assert len(lh.get_logger().handlers) >= 1

    def test_handler_has_formatter(self):
        lh = loghandler("HANDLE_FMT")
        lh.handle("PRINT")
        handler = lh.get_logger().handlers[-1]
        assert handler.formatter is not None


@pytest.mark.unit
class TestLoghandlerConvenienceMethods:
    """Test the shortcut logging methods."""

    def test_debug_logs_at_debug_level(self, caplog):
        lh = loghandler("CONV_DEBUG")
        lh.level("DEBUG")
        with caplog.at_level(logging.DEBUG, logger="CONV_DEBUG"):
            lh.debug("test debug msg")
        assert "test debug msg" in caplog.text

    def test_info_logs_at_info_level(self, caplog):
        lh = loghandler("CONV_INFO")
        lh.level("INFO")
        with caplog.at_level(logging.INFO, logger="CONV_INFO"):
            lh.info("test info msg")
        assert "test info msg" in caplog.text

    def test_warning_logs_at_warning_level(self, caplog):
        lh = loghandler("CONV_WARN")
        with caplog.at_level(logging.WARNING, logger="CONV_WARN"):
            lh.warning("test warning msg")
        assert "test warning msg" in caplog.text

    def test_error_logs_at_error_level(self, caplog):
        lh = loghandler("CONV_ERR")
        with caplog.at_level(logging.ERROR, logger="CONV_ERR"):
            lh.error("test error msg")
        assert "test error msg" in caplog.text

    def test_critical_logs_at_critical_level(self, caplog):
        lh = loghandler("CONV_CRIT")
        with caplog.at_level(logging.CRITICAL, logger="CONV_CRIT"):
            lh.critical("test critical msg")
        assert "test critical msg" in caplog.text
