#!/usr/bin/env python3

__app__ = "Artnet-Server"
__VERSION__ = "0.9"
__DATE__ = "21.04.2026"
__author__ = "Markus Schiesser"
__contact__ = "M.Schiesser@gmail.com"

import socket
import threading
import logging


class Lib485:
    def __init__(self, host='localhost', port=9020, callback=None, logger=None):

        _libName = str(__name__.rsplit('.', 1)[-1])
        self._log = logging.getLogger(logger + '.' + _libName + '.' + self.__class__.__name__)

        self._log.debug('Create Lib485 Server Object')

        self._host = host
        self._port = port
        self._callback = callback
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self._host, self._port))

        self.listen()

    def listen(self):
        self._sock.listen()
        while True:
            client, address = self._sock.accept()
            client.settimeout(60)
            threading.Thread(target=self.listenToClient, args=(client, address), daemon=True).start()

    def listenToClient(self, client, address):
        self._log.info('Connected by %s', address)
        size = 1024
        while True:
            try:
                data = client.recv(size)
                if data:
                    self._log.debug('Received data: %s', list(data))
                    self._callback(data)
                else:
                    self._log.info('Client disconnected: %s', address)
                    client.close()
                    return
            except Exception as e:
                self._log.error('Connection closed by client %s: %s', address, e)
                client.close()
                return


class ArtNet:
    def __init__(self, host='localhost', port=6454, callback=None, logger=None):

        _libName = str(__name__.rsplit('.', 1)[-1])
        self._log = logging.getLogger(logger + '.' + _libName + '.' + self.__class__.__name__)

        self._log.debug('Create ArtNet Server Object')

        self._host = host
        self._port = port
        self._callback = callback
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self._host, self._port))

        self.listen()

    def listen(self):
        while True:
            data = self._sock.recv(10240)

            if len(data) < 18:
                continue

            # Validate Art-Net header: "Art-Net\0"
            if data[0:7] != b"Art-Net" or data[7] != 0:
                self._log.debug('Valid Art-Net header received: %s', data[0:8])
                continue

            # OpDmx = 0x5000 (little-endian: low byte 0x00, high byte 0x50)
            if data[8] != 0x00 or data[9] != 0x50:
                continue

            length = (data[16] << 8) | data[17]
            dmx = data[18:18 + length]

            self._log.debug('Artnet frame received, length: %d, data: %s', length, dmx)
            self._callback(dmx)


class callbackTest:

    def callme(self, data):
        print('Callmeback', data)

