# Artnet2DMX Gateway

Artnet2DMX receives Art-Net DMX packets on UDP and forwards them to a DMX serial interface.

## Features

- Art-Net OpDmx listener (default UDP port 6454)
- DMX output over serial (default /dev/ttyUSB0)
- Two forwarding modes:
  - THROUGH: forward every frame
  - CHANGES: forward only when channel data changed
- Structured logging:
  - Console, syslog, or logfile output
  - Logfile rotation enabled (10 MiB max size, 5 backup files)
- Per-channel change logs in CHANGES mode (index and old/new value)

## Project Layout

```
artnet2dmx.py              application entry point
artnet2dmx.yaml            runtime configuration
artnet2dmx.service         example systemd service unit
requirements.txt           Python dependencies
requirements-dev.txt       development/test dependencies
src/
  artnet2dmx/              main package
    __init__.py            package exports
    artnet_server.py       Art-Net UDP server
    dmx_serial.py          DMX serial writer and change detection
    logger.py              logger setup and rotating file handler
tests/                     pytest unit tests
  conftest.py              shared fixtures and helpers
  test_artnet_server.py    Art-Net server tests
  test_dmx_serial.py       DMX serial tests
  test_logger.py           logger tests
  test_main.py             entry point tests
```

## Requirements

- Linux host (recommended for serial DMX output)
- Python 3.11+
- A USB/serial DMX interface

Python dependencies are listed in requirements.txt.

## Installation

1. Clone or copy this project to a fixed directory, for example:
   - /opt/artnet2dmx
2. Create and populate a virtual environment:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Configuration

Edit artnet2dmx.yaml:

```yaml
app:
  name: Artnet2DMX Gateway
  version: "1.0.0"

logging:
  name: ARTNET2DMX
  mode: LOGFILE        # PRINT | LOGFILE | SYSLOG
  # mode: SYSLOG
  # server: localhost  # only used for SYSLOG mode
  level: INFO          # DEBUG | INFO
  file: ./artnet2dmx.log

server:
  host: 0.0.0.0
  port: 6454
  # mode: THROUGH     # forward every packet
  mode: CHANGES       # only forward when data changes
  serial: /dev/ttyUSB0
```

Notes:

- LOGFILE mode uses rotating file logs with these limits:
  - maxBytes = 10485760 (10 MiB)
  - backupCount = 5
- In CHANGES mode, every changed channel is logged as:
  - DMX index <n> changed: <old> -> <new>

## Run Manually

From the project root:

```bash
. .venv/bin/activate
python artnet2dmx.py
```

## Run with systemd

The repository includes an example unit file: artnet2dmx.service.

1. Adjust paths in artnet2dmx.service to your install directory if needed.
2. Install the service file:

```bash
sudo cp artnet2dmx.service /etc/systemd/system/artnet2dmx.service
sudo systemctl daemon-reload
sudo systemctl enable --now artnet2dmx.service
```

3. Check status and logs:

```bash
systemctl status artnet2dmx.service
journalctl -u artnet2dmx.service -f
```

## Troubleshooting

- Serial device not found:
  - Verify the configured serial path (for example /dev/ttyUSB0)
  - Check permissions/groups for the service user
- No Art-Net data received:
  - Verify bind host/port in config
  - Confirm sender targets this host and UDP 6454
- Service fails to start:
  - Validate service file path and ExecStart interpreter
  - Ensure dependencies are installed in .venv

## Testing

The project uses pytest. Tests mock hardware dependencies (serial port, fcntl) so they
run on any platform without physical DMX hardware.

Install test dependencies:

```bash
. .venv/bin/activate
pip install -r requirements-dev.txt
```

Run all tests:

```bash
pytest
```

Run with coverage report:

```bash
pytest --cov=src/artnet2dmx --cov-report=term-missing
```

Run a specific test module:

```bash
pytest tests/test_artnet_server.py -v
```
