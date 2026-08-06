"""Shared fixtures for artnet2dmx test suite."""

import sys
from unittest.mock import MagicMock

import pytest


# --- Mock platform-specific modules before any src imports ---
# fcntl is Linux-only; serial requires hardware. We mock both so tests run anywhere.

_mock_fcntl = MagicMock()
_mock_serial_module = MagicMock()

# Provide constants that DMXSerial references from the serial module
_mock_serial_module.EIGHTBITS = 8
_mock_serial_module.PARITY_NONE = "N"
_mock_serial_module.STOPBITS_TWO = 2

sys.modules.setdefault("fcntl", _mock_fcntl)
sys.modules.setdefault("serial", _mock_serial_module)


@pytest.fixture()
def mock_serial():
    """Return a fresh MagicMock representing a serial.Serial instance."""
    mock = MagicMock()
    _mock_serial_module.Serial.return_value = mock
    return mock


@pytest.fixture()
def mock_fcntl():
    """Return the mocked fcntl module for asserting ioctl calls."""
    _mock_fcntl.reset_mock()
    return _mock_fcntl


def build_artnet_packet(dmx_data: bytes, universe: int = 0) -> bytes:
    """Construct a minimal valid Art-Net OpDmx packet.

    Args:
        dmx_data: DMX channel values (up to 512 bytes).
        universe: Art-Net universe (default 0).

    Returns:
        Complete Art-Net OpDmx packet as bytes.
    """
    header = b"Art-Net\x00"  # 8 bytes: ID
    opcode = b"\x00\x50"  # 2 bytes: OpDmx little-endian
    proto_ver = b"\x00\x0e"  # 2 bytes: protocol version 14
    sequence = b"\x00"  # 1 byte
    physical = b"\x00"  # 1 byte
    sub_uni = (universe & 0xFF).to_bytes(1, "little")  # 1 byte
    net = ((universe >> 8) & 0x7F).to_bytes(1, "little")  # 1 byte
    length = len(dmx_data).to_bytes(2, "big")  # 2 bytes big-endian

    return header + opcode + proto_ver + sequence + physical + sub_uni + net + length + dmx_data
