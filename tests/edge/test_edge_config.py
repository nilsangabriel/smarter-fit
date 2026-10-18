"""Unit tests for Edge configuration and path resolution."""

import os
from pathlib import Path
from smarter_fit.edge.config import EdgeConfig


def test_edge_config_paths():
    assert EdgeConfig.PROJECT_ROOT.exists()
    assert EdgeConfig.ASSETS_DIR.exists()
    assert EdgeConfig.IMAGES_DIR.exists()
    assert EdgeConfig.CAT_GIF_PATH.exists()
    assert EdgeConfig.RUNTIME_DIR.exists()


def test_edge_config_server_url():
    assert isinstance(EdgeConfig.SERVER_URL, str)
    assert EdgeConfig.SERVER_URL.startswith("http")
