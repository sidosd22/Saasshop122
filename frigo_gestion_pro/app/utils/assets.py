"""Runtime locations of bundled files for source runs and PyInstaller builds.

In a frozen build, modules live inside the PYZ archive, so ``__file__`` does
not point at real folders. Bundled data is placed under ``<bundle>/app/`` by
the spec file, so every lookup goes through ``app_dir()``.
"""
from __future__ import annotations

import sys
from pathlib import Path


def app_dir() -> Path:
    """Return the ``app`` folder holding assets, i18n catalogs and fonts."""
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        return base / "app"
    return Path(__file__).resolve().parents[1]


def assets_dir() -> Path:
    """Return the bundled assets directory in source or frozen execution."""
    return app_dir() / "assets"


def i18n_dir() -> Path:
    """Return the folder containing the translation catalogs."""
    return app_dir() / "i18n"


def asset_path(name: str) -> str:
    """Return an absolute filesystem path for a bundled asset."""
    return str(assets_dir() / name)
