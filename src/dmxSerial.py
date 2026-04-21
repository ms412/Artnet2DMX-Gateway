#!/usr/bin/env python3

__app__ = "DMX-Serial"
__VERSION__ = "0.9"
__DATE__ = "21.04.2026"
__author__ = "Markus Schiesser"
__contact__ = "M.Schiesser@gmail.com"


import time
import os
import logging

if os.name == "posix":
    import fcntl
    import serial
else:
    import serial


class DMXSerial:
    def __init__(self, port="/dev/ttyUSB0", logger=None):

        _libName = str(__name__.rsplit('.', 1)[-1])
        self._log = logging.getLogger(logger + '.' + _libName + '.' + self.__class__.__name__)

        self._log.debug('Create DMXSerial Object')

        self._serial = serial.Serial(port)
        self._serial.baudrate = 250000
        self._serial.bytesize = serial.EIGHTBITS
        self._serial.parity = serial.PARITY_NONE
        self._serial.stopbits = serial.STOPBITS_TWO
        self._serial.xonoff = False

        self._dmxDataStore = [0] * 512

    def send(self, data):
        fcntl.ioctl(self._serial, 0x5427)  # TIOCSBRK – start DMX break
        time.sleep(0.0001)
        fcntl.ioctl(self._serial, 0x5428)  # TIOCCBRK – end DMX break
        self._serial.write(bytes((0,)))     # DMX start code
        self._serial.write(bytes(data))
        self._log.debug('DMX write data: %s', list(data))
        self._serial.flush()

    def compare(self, dmxData):
        length = min(len(dmxData), len(self._dmxDataStore))
        temp = self._dmxDataStore.copy()
        self._dmxDataStore[0:length] = dmxData

        changed = False
        for index in range(length):
            previous = temp[index]
            current = self._dmxDataStore[index]
            if previous != current:
                changed = True
                self._log.info('DMX index %d changed: %d -> %d', index, previous, current)

        if changed:
            self.send(self._dmxDataStore)
