#!/usr/bin/env python3
"""artnet2dmx Gateway — Art-Net to DMX serial bridge.

Receives Art-Net DMX packets on UDP and forwards them to a serial DMX interface.
"""

__app__ = "artnet2dmx Gateway"
__date__ = "21.04.2026"
__author__ = "Markus Schiesser"
__contact__ = "M.Schiesser@gmail.com"
__license__ = "Beerware License Version 42"

import sys
import yaml

from src.artnet2dmx.logger import loghandler
from src.artnet2dmx.artnet_server import ArtNet
from src.artnet2dmx.dmx_serial import DMXSerial


def main() -> None:
    """Load configuration, set up logging, and start the Art-Net listener."""
    config_path = "artnet2dmx.yaml"
    try:
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)
    except OSError as e:
        sys.exit(f"Cannot open config file {config_path!r}: {e}")

    app_cfg = config.get("app", {})
    app_version = app_cfg.get("version")

    log_cfg = config.get("logging", {})
    log_name = log_cfg.get("name", "ARTNET2DMX")

    lh = loghandler(log_name)
    lh.level(log_cfg.get("level", "INFO"))
    lh.handle(
        log_cfg.get("mode", "PRINT"),
        {
            "LOGSERVER": log_cfg.get("server", "localhost"),
            "LOGFILE": log_cfg.get("file", "./artnet2dmx.log"),
        },
    )

    logger = lh.get_logger()
    logger.info("Starting %s v%s", __app__, app_version)

    srv_cfg = config.get("server", {})
    host = srv_cfg.get("host", "0.0.0.0")
    port = int(srv_cfg.get("port", 6454))
    serial_port = srv_cfg.get("serial", "/dev/ttyUSB0")
    mode = srv_cfg.get("mode", "CHANGES").upper()

    dmx = DMXSerial(port=serial_port, logger=log_name)

    callback = dmx.send if mode == "THROUGH" else dmx.compare

    logger.info("Listening for Art-Net on %s:%d (mode: %s)", host, port, mode)
    ArtNet(host=host, port=port, callback=callback, logger=log_name)


if __name__ == "__main__":
    main()
