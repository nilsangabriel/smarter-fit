"""Centralized configuration and runtime path resolution for the Edge Subsystem."""

import os
from pathlib import Path

# Base directories
PACKAGE_ROOT = Path(__file__).resolve().parent
SRC_ROOT = PACKAGE_ROOT.parent.parent
PROJECT_ROOT = SRC_ROOT.parent

# Asset paths
ASSETS_DIR = PROJECT_ROOT / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
CAT_GIF_PATH = IMAGES_DIR / "cat.gif"

# Runtime directory for ephemeral state (IPC and backups)
RUNTIME_DIR = PROJECT_ROOT / ".runtime"
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

# IPC files
COMMAND_FILE = RUNTIME_DIR / "record_commands.json"
STATUS_FILE = RUNTIME_DIR / "record_status.json"
STATUS_BACKUP_FILE = RUNTIME_DIR / "status_backup.json"
UID_BACKUP_FILE = RUNTIME_DIR / "uid_backup.txt"
QR_CODE_PATH = RUNTIME_DIR / "GeneratedQRCode.png"

# Server URLs and Cloudinary
SERVER_URL = os.getenv("SMARTERFIT_SERVER_URL", "https://pd20.onrender.com/uploadVideo")
EDGE_PORT = int(os.getenv("SMARTERFIT_EDGE_PORT", "5000"))
EDGE_HOST = os.getenv("SMARTERFIT_EDGE_HOST", "0.0.0.0")

class EdgeConfig:
    PACKAGE_ROOT = PACKAGE_ROOT
    PROJECT_ROOT = PROJECT_ROOT
    ASSETS_DIR = ASSETS_DIR
    IMAGES_DIR = IMAGES_DIR
    CAT_GIF_PATH = CAT_GIF_PATH
    RUNTIME_DIR = RUNTIME_DIR
    COMMAND_FILE = COMMAND_FILE
    STATUS_FILE = STATUS_FILE
    STATUS_BACKUP_FILE = STATUS_BACKUP_FILE
    UID_BACKUP_FILE = UID_BACKUP_FILE
    QR_CODE_PATH = QR_CODE_PATH
    SERVER_URL = SERVER_URL
    EDGE_PORT = EDGE_PORT
    EDGE_HOST = EDGE_HOST
