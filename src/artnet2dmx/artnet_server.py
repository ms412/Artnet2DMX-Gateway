#!/usr/bin/env python3
"""Art-Net UDP server for receiving DMX data over the network."""

__app__ = "Artnet-Server"
__version__ = "1.0"
__date__ = "21.04.2026"
__author__ = "Markus Schiesser"
__contact__ = "M.Schiesser@gmail.com"

import socket
import logging
from typing import Callable


class ArtNet:
    """Art-Net UDP listener that parses OpDmx packets and forwards DMX data via callback.

    Binds to the specified host/port and listens for Art-Net packets indefinitely.
    Valid OpDmx frames are parsed and the extracted DMX channel data is passed to the
    provided callback function.

    Args:
        host: IP address to bind the UDP socket to.
        port: UDP port to listen on (Art-Net default is 6454).
        callback: Function called with raw DMX bytes for each valid OpDmx frame.
        logger: Parent logger name for hierarchical logging.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6454,
        callback: Callable[[bytes], None] | None = None,
        logger: str | None = None,
    ) -> None:
        _lib_name = str(__name__.rsplit(".", 1)[-1])
        self._log = logging.getLogger(f"{logger}.{_lib_name}.{self.__class__.__name__}")
        self._log.debug("Create ArtNet Server Object")

        self._host = host
        self._port = port
        self._callback = callback

        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self._host, self._port))

        self.listen()

    def listen(self) -> None:
        """Block and continuously receive Art-Net UDP packets.

        Validates the Art-Net header and OpDmx opcode, then extracts DMX
        channel data and invokes the callback.
        """
        while True:
            data = self._sock.recv(10240)

            if len(data) < 18:
                continue

            # Validate Art-Net header: "Art-Net\0"
            if data[0:7] != b"Art-Net" or data[7] != 0:
                self._log.debug("Invalid Art-Net header: %s", data[0:8])
                continue

            # OpDmx = 0x5000 (little-endian: low byte 0x00, high byte 0x50)
            if data[8] != 0x00 or data[9] != 0x50:
                continue

            length = (data[16] << 8) | data[17]
            dmx = data[18 : 18 + length]

            self._log.debug("Art-Net frame received, length: %d, data: %s", length, list(dmx))

            if self._callback:
                self._callback(dmx)
