"""Runtime access to bundled visual assets for source and PyInstaller builds."""
from __future__ import annotations

import sys
from pathlib import Path


def assets_dir() -> Path:
    """Return the bundled assets directory in source or frozen execution."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "app" / "assets"
    return Path(__file__).resolve().parents[1] / "assets"


def asset_path(name: str) -> str:
    """Return an absolute filesystem path for a bundled asset."""
    return str(assets_dir() / name)
