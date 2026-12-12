# -*- mode: python ; coding: utf-8 -*-
import os
from PyInstaller.utils.hooks import collect_submodules

# Paths are resolved from this spec file's folder (packaging/), so the build
# works whatever the current working directory is.
PROJECT_ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
PACKAGE_PARENT = os.path.abspath(os.path.join(PROJECT_ROOT, ".."))

hiddenimports = collect_submodules("frigo_gestion_pro.app")

a = Analysis(
    [os.path.join(PROJECT_ROOT, "app", "main.py")],
    pathex=[PACKAGE_PARENT],
    binaries=[],
    datas=[
        (os.path.join(PROJECT_ROOT, "app", "i18n"), "app/i18n"),
        (os.path.join(PROJECT_ROOT, "app", "assets"), "app/assets"),
    ],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FrigoManager",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=os.path.join(PROJECT_ROOT, "app", "assets", "frigo_manager.ico"),
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="FrigoManager",
)
