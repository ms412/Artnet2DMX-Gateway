"""Tests for the artnet2dmx.py main entry point."""

from unittest.mock import patch, MagicMock, mock_open

import pytest
import yaml


SAMPLE_CONFIG = {
    "app": {"name": "Artnet2DMX Gateway", "version": "0.9.1"},
    "logging": {
        "name": "ARTNET2DMX",
        "mode": "PRINT",
        "level": "INFO",
        "file": "./test.log",
    },
    "server": {
        "host": "0.0.0.0",
        "port": 6454,
        "mode": "CHANGES",
        "serial": "/dev/ttyTEST",
    },
}


def _run_main_with_config(config: dict):
    """Helper: patch IO dependencies and run main() with given config."""
    config_yaml = yaml.dump(config)

    with (
        patch("builtins.open", mock_open(read_data=config_yaml)),
        patch("artnet2dmx.DMXSerial") as mock_dmx_cls,
        patch("artnet2dmx.ArtNet") as mock_artnet_cls,
    ):
        mock_dmx = MagicMock()
        mock_dmx_cls.return_value = mock_dmx

        import artnet2dmx

        artnet2dmx.main()

        return mock_dmx, mock_dmx_cls, mock_artnet_cls


@pytest.mark.unit
class TestMainConfigLoading:
    """Test configuration loading and error handling."""

    def test_exits_on_missing_config(self):
        with patch("builtins.open", side_effect=OSError("No such file")):
            import artnet2dmx

            with pytest.raises(SystemExit):
                artnet2dmx.main()

    def test_loads_yaml_config(self):
        _, _, mock_artnet_cls = _run_main_with_config(SAMPLE_CONFIG)

        # ArtNet should be called with config values
        mock_artnet_cls.assert_called_once()
        call_kwargs = mock_artnet_cls.call_args[1]
        assert call_kwargs["host"] == "0.0.0.0"
        assert call_kwargs["port"] == 6454


@pytest.mark.unit
class TestMainModeSelection:
    """Test that the correct callback is wired based on mode."""

    def test_changes_mode_uses_compare_callback(self):
        config = {**SAMPLE_CONFIG, "server": {**SAMPLE_CONFIG["server"], "mode": "CHANGES"}}
        mock_dmx, _, mock_artnet_cls = _run_main_with_config(config)
        callback = mock_artnet_cls.call_args[1]["callback"]
        assert callback == mock_dmx.compare

    def test_through_mode_uses_send_callback(self):
        config = {**SAMPLE_CONFIG, "server": {**SAMPLE_CONFIG["server"], "mode": "THROUGH"}}
        mock_dmx, _, mock_artnet_cls = _run_main_with_config(config)
        callback = mock_artnet_cls.call_args[1]["callback"]
        assert callback == mock_dmx.send

    def test_mode_is_case_insensitive(self):
        config = {**SAMPLE_CONFIG, "server": {**SAMPLE_CONFIG["server"], "mode": "through"}}
        mock_dmx, _, mock_artnet_cls = _run_main_with_config(config)
        callback = mock_artnet_cls.call_args[1]["callback"]
        assert callback == mock_dmx.send


@pytest.mark.unit
class TestMainDMXSetup:
    """Test that DMXSerial is configured correctly."""

    def test_dmx_serial_receives_configured_port(self):
        _, mock_dmx_cls, _ = _run_main_with_config(SAMPLE_CONFIG)
        mock_dmx_cls.assert_called_once_with(port="/dev/ttyTEST", logger="ARTNET2DMX")
