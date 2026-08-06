"""Tests for src.artnet2dmx.dmx_serial module."""

import sys
from unittest.mock import MagicMock, patch, call

import pytest

from src.artnet2dmx import dmx_serial as dmx_serial_mod
from src.artnet2dmx.dmx_serial import DMXSerial

# Grab the fcntl mock that was injected into sys.modules by conftest
_fcntl_mock = sys.modules["fcntl"]


@pytest.fixture()
def dmx(mock_serial):
    """Create a DMXSerial instance with mocked serial port and inject fcntl."""
    _fcntl_mock.reset_mock()
    obj = DMXSerial(port="/dev/ttyTEST", logger="TEST")
    obj._serial = mock_serial
    # Inject fcntl into the module namespace so send() can find it on Windows
    dmx_serial_mod.fcntl = _fcntl_mock
    _fcntl_mock.reset_mock()
    return obj


@pytest.mark.unit
class TestDMXSerialInit:
    """Test DMXSerial construction."""

    def test_creates_serial_connection(self, mock_serial):
        import serial as serial_mod

        _fcntl_mock.reset_mock()
        DMXSerial(port="/dev/ttyTEST", logger="TEST")
        serial_mod.Serial.assert_called_with("/dev/ttyTEST")

    def test_initial_data_store_is_zeros(self, mock_serial):
        _fcntl_mock.reset_mock()
        obj = DMXSerial(port="/dev/ttyTEST", logger="TEST")
        assert obj._dmx_data_store == [0] * 512

    def test_serial_configuration(self, mock_serial):
        _fcntl_mock.reset_mock()
        obj = DMXSerial(port="/dev/ttyTEST", logger="TEST")
        ser = mock_serial
        assert ser.baudrate == 250000


@pytest.mark.unit
class TestDMXSerialSend:
    """Test the send() method."""

    def test_send_issues_break_and_writes_data(self, dmx, mock_serial):
        data = [100, 200, 50]
        dmx.send(data)

        # Verify ioctl calls for DMX break
        ioctl_calls = _fcntl_mock.ioctl.call_args_list
        assert len(ioctl_calls) == 2
        # TIOCSBRK
        assert ioctl_calls[0] == call(mock_serial, 0x5427)
        # TIOCCBRK
        assert ioctl_calls[1] == call(mock_serial, 0x5428)

    def test_send_writes_start_code_then_data(self, dmx, mock_serial):
        data = [10, 20, 30]
        dmx.send(data)

        write_calls = mock_serial.write.call_args_list
        # First write: start code (0x00)
        assert write_calls[0] == call(bytes((0,)))
        # Second write: DMX data
        assert write_calls[1] == call(bytes(data))

    def test_send_flushes_serial(self, dmx, mock_serial):
        dmx.send([1, 2, 3])
        mock_serial.flush.assert_called_once()

    def test_send_handles_bytes_input(self, dmx, mock_serial):
        data = b"\x10\x20\x30"
        dmx.send(data)
        write_calls = mock_serial.write.call_args_list
        assert write_calls[1] == call(bytes(data))


@pytest.mark.unit
class TestDMXSerialCompare:
    """Test the compare() method (change detection mode)."""

    def test_compare_no_change_does_not_send(self, dmx, mock_serial):
        # Initial store is all zeros; send all zeros — no change
        dmx.compare([0, 0, 0])
        _fcntl_mock.ioctl.assert_not_called()

    def test_compare_with_changes_triggers_send(self, dmx, mock_serial):
        dmx.compare([255, 128, 0])
        # Should have called ioctl (send was triggered)
        assert _fcntl_mock.ioctl.called

    def test_compare_updates_data_store(self, dmx, mock_serial):
        dmx.compare([10, 20, 30])
        assert dmx._dmx_data_store[0] == 10
        assert dmx._dmx_data_store[1] == 20
        assert dmx._dmx_data_store[2] == 30
        # Remainder stays at 0
        assert dmx._dmx_data_store[3] == 0

    def test_compare_sends_full_512_frame(self, dmx, mock_serial):
        dmx.compare([100])
        # The sent data should be the full 512-byte store
        write_calls = mock_serial.write.call_args_list
        sent_data = write_calls[1][0][0]  # second write call, first positional arg
        assert len(sent_data) == 512
        assert sent_data[0] == 100

    def test_compare_second_call_same_data_no_send(self, dmx, mock_serial):
        dmx.compare([50, 60])
        _fcntl_mock.reset_mock()
        mock_serial.reset_mock()
        # Same data again — should not trigger send
        dmx.compare([50, 60])
        _fcntl_mock.ioctl.assert_not_called()

    def test_compare_logs_changed_channels(self, dmx, mock_serial, caplog):
        import logging

        with caplog.at_level(logging.INFO):
            dmx.compare([0, 0, 255])
        assert "DMX index 2 changed: 0 -> 255" in caplog.text

    def test_compare_handles_partial_data(self, dmx, mock_serial):
        # Send less than 512 channels
        short_data = [128] * 10
        dmx.compare(short_data)
        assert dmx._dmx_data_store[:10] == [128] * 10
        assert dmx._dmx_data_store[10:] == [0] * 502
