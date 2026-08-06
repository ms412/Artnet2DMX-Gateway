#!/usr/bin/env python3
"""DMX serial writer with change-detection support."""

__app__ = "DMX-Serial"
__version__ = "1.0"
__date__ = "21.04.2026"
__author__ = "Markus Schiesser"
__contact__ = "M.Schiesser@gmail.com"

import time
import os
import logging

if os.name == "posix":
    import fcntl

import serial


class DMXSerial:
    """Handles DMX output over a serial interface.

    Supports two operating modes via its public methods:
      - send(): unconditionally write DMX data to the serial port.
      - compare(): only write when channel values have changed.

    Args:
        port: Serial device path (e.g. /dev/ttyUSB0).
        logger: Parent logger name for hierarchical logging.
    """

    def __init__(self, port: str = "/dev/ttyUSB0", logger: str | None = None) -> None:
        _lib_name = str(__name__.rsplit(".", 1)[-1])
        self._log = logging.getLogger(f"{logger}.{_lib_name}.{self.__class__.__name__}")
        self._log.debug("Create DMXSerial Object")

        self._serial = serial.Serial(port)
        self._serial.baudrate = 250000
        self._serial.bytesize = serial.EIGHTBITS
        self._serial.parity = serial.PARITY_NONE
        self._serial.stopbits = serial.STOPBITS_TWO
        self._serial.xonoff = False

        self._dmx_data_store: list[int] = [0] * 512

    def send(self, data: bytes | list[int]) -> None:
        """Send a full DMX frame over the serial port.

        Issues a DMX break via ioctl, then writes the start code followed by
        the channel data.

        Args:
            data: Raw DMX channel values to transmit.
        """
        fcntl.ioctl(self._serial, 0x5427)  # TIOCSBRK – start DMX break
        time.sleep(0.0001)
        fcntl.ioctl(self._serial, 0x5428)  # TIOCCBRK – end DMX break
        self._serial.write(bytes((0,)))  # DMX start code
        self._serial.write(bytes(data))
        self._log.debug("DMX write data: %s", list(data))
        self._serial.flush()

    def compare(self, dmx_data: bytes | list[int]) -> None:
        """Compare incoming DMX data against stored state and send only on change.

        Logs each changed channel index with old and new values at INFO level.

        Args:
            dmx_data: Incoming DMX channel values to compare against the store.
        """
        length = min(len(dmx_data), len(self._dmx_data_store))
        previous = self._dmx_data_store.copy()
        self._dmx_data_store[0:length] = dmx_data

        changed = False
        for index in range(length):
            old_value = previous[index]
            new_value = self._dmx_data_store[index]
            if old_value != new_value:
                changed = True
                self._log.info("DMX index %d changed: %d -> %d", index, old_value, new_value)

        if changed:
            self.send(self._dmx_data_store)
