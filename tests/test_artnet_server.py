"""Tests for src.artnet2dmx.artnet_server module."""

import socket
from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import build_artnet_packet


@pytest.mark.unit
class TestArtNetPacketParsing:
    """Test Art-Net packet validation and DMX extraction.

    Since ArtNet.__init__ calls listen() which blocks forever, we test by
    patching the socket to return controlled data and raise an exception to
    break out of the loop.
    """

    def _create_server_with_packets(self, packets: list[bytes]):
        """Helper: create an ArtNet instance that processes the given packets then stops.

        Uses a side_effect on sock.recv that yields packets then raises
        KeyboardInterrupt to exit the listen loop.
        """
        callback = MagicMock()

        with patch("src.artnet2dmx.artnet_server.socket.socket") as mock_sock_cls:
            mock_sock = MagicMock()
            mock_sock_cls.return_value = mock_sock

            # recv returns each packet in sequence, then raises to exit
            mock_sock.recv.side_effect = packets + [KeyboardInterrupt()]

            from src.artnet2dmx.artnet_server import ArtNet

            with pytest.raises(KeyboardInterrupt):
                ArtNet(host="127.0.0.1", port=6454, callback=callback, logger="TEST")

        return callback

    def test_valid_opdmx_invokes_callback(self):
        dmx_data = bytes([100, 150, 200])
        packet = build_artnet_packet(dmx_data)
        callback = self._create_server_with_packets([packet])
        callback.assert_called_once()
        received = callback.call_args[0][0]
        assert bytes(received) == dmx_data

    def test_short_packet_is_ignored(self):
        # Less than 18 bytes — should be discarded
        short = b"Art-Net\x00\x00\x50" + b"\x00" * 5
        callback = self._create_server_with_packets([short])
        callback.assert_not_called()

    def test_invalid_header_is_ignored(self):
        # Wrong header ID
        bad = b"NotANet\x00\x00\x50" + b"\x00" * 10
        callback = self._create_server_with_packets([bad])
        callback.assert_not_called()

    def test_non_opdmx_opcode_is_ignored(self):
        # Valid header but wrong opcode (OpPoll = 0x2000)
        packet = b"Art-Net\x00\x00\x20" + b"\x00" * 8 + b"\x00\x03" + b"\x01\x02\x03"
        callback = self._create_server_with_packets([packet])
        callback.assert_not_called()

    def test_multi_channel_dmx_extraction(self):
        dmx_data = bytes(range(256)) + bytes(range(256))  # 512 channels
        packet = build_artnet_packet(dmx_data)
        callback = self._create_server_with_packets([packet])
        received = callback.call_args[0][0]
        assert bytes(received) == dmx_data

    def test_multiple_valid_packets(self):
        pkt1 = build_artnet_packet(bytes([10, 20]))
        pkt2 = build_artnet_packet(bytes([30, 40, 50]))
        callback = self._create_server_with_packets([pkt1, pkt2])
        assert callback.call_count == 2

    def test_no_callback_does_not_crash(self):
        """ArtNet with callback=None should silently discard valid frames."""
        dmx_data = bytes([1, 2, 3])
        packet = build_artnet_packet(dmx_data)

        with patch("src.artnet2dmx.artnet_server.socket.socket") as mock_sock_cls:
            mock_sock = MagicMock()
            mock_sock_cls.return_value = mock_sock
            mock_sock.recv.side_effect = [packet, KeyboardInterrupt()]

            from src.artnet2dmx.artnet_server import ArtNet

            with pytest.raises(KeyboardInterrupt):
                ArtNet(host="127.0.0.1", port=6454, callback=None, logger="TEST")
        # No exception means success


@pytest.mark.unit
class TestArtNetSocketSetup:
    """Test that the UDP socket is configured correctly."""

    def test_binds_to_specified_host_port(self):
        with patch("src.artnet2dmx.artnet_server.socket.socket") as mock_sock_cls:
            mock_sock = MagicMock()
            mock_sock_cls.return_value = mock_sock
            mock_sock.recv.side_effect = KeyboardInterrupt()

            from src.artnet2dmx.artnet_server import ArtNet

            with pytest.raises(KeyboardInterrupt):
                ArtNet(host="192.168.1.100", port=9999, callback=None, logger="TEST")

            mock_sock.bind.assert_called_once_with(("192.168.1.100", 9999))

    def test_creates_udp_socket(self):
        with patch("src.artnet2dmx.artnet_server.socket.socket") as mock_sock_cls:
            mock_sock = MagicMock()
            mock_sock_cls.return_value = mock_sock
            mock_sock.recv.side_effect = KeyboardInterrupt()

            from src.artnet2dmx.artnet_server import ArtNet

            with pytest.raises(KeyboardInterrupt):
                ArtNet(host="127.0.0.1", port=6454, callback=None, logger="TEST")

            mock_sock_cls.assert_called_once_with(socket.AF_INET, socket.SOCK_DGRAM)

    def test_sets_reuseaddr(self):
        with patch("src.artnet2dmx.artnet_server.socket.socket") as mock_sock_cls:
            mock_sock = MagicMock()
            mock_sock_cls.return_value = mock_sock
            mock_sock.recv.side_effect = KeyboardInterrupt()

            from src.artnet2dmx.artnet_server import ArtNet

            with pytest.raises(KeyboardInterrupt):
                ArtNet(host="127.0.0.1", port=6454, callback=None, logger="TEST")

            mock_sock.setsockopt.assert_called_once_with(
                socket.SOL_SOCKET, socket.SO_REUSEADDR, 1
            )
