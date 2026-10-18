# Edge Deployment Guide (Raspberry Pi)

## Prerequisites

- Raspberry Pi 4 Model B (4GB or 8GB recommended)
- Raspberry Pi OS (64-bit) with desktop GUI
- USB Webcam or Raspberry Pi Camera Module
- Python 3.9+

## Installation

1. Clone repository and install dependencies:
```bash
git clone https://github.com/nilsangabriel/smarter-fit.git
cd smarter-fit
pip install -r requirements.txt
pip install -e .
```

2. Configure environment:
```bash
cp .env.example .env
nano .env  # Add Cloudinary credentials and server URL
```

3. Run the edge supervisor daemon:
```bash
python -m smarter_fit.edge.daemon
# or using console script:
# smarterfit-edge
```

## Systemd Service (Optional Autostart)

To automatically start SmarterFit on boot:

```ini
[Unit]
Description=SmarterFit Edge Kiosk Daemon
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/smarter-fit
EnvironmentFile=/home/pi/smarter-fit/.env
ExecStart=/usr/bin/python3 -m smarter_fit.edge.daemon
Restart=on-failure

[Install]
WantedBy=multi-user.target
```
