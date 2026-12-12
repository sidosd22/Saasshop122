"""
Application Configuration and Path Management
"""
import os
import sys
from pathlib import Path
from typing import Optional


class AppConfig:
    """Application configuration and file system path manager."""

    APP_NAME = "Frigo Manager"
    APP_CODE = "FrigoGestionPro"
    VERSION = "1.1.2"
    BUILD_NUMBER = 1102
    TARGET_MARKET = "Global / Multi-country Cold Storage"
    DEFAULT_CURRENCY = "DZD"  # Algerian Dinar (د.ج)
    DEFAULT_CURRENCY_SYMBOL_AR = "د.ج"
    DEFAULT_CURRENCY_SYMBOL_FR = "DA"
    DEFAULT_LOCALE = "fr"  # Default to 'fr' or 'ar'
    SUPPORTED_LOCALES = ["fr", "ar", "en"]

    # Storage and Billing Constants
    DEFAULT_FREINTE_PERCENTAGE = 2.0  # Default 2%
    DEFAULT_TAX_RATE = 19.0  # Country profile overrides this when another region is selected

    def __init__(self, base_data_dir: Optional[str] = None):
        self._data_dir = self._resolve_data_dir(base_data_dir)
        self._ensure_directories()

    def _resolve_data_dir(self, custom_dir: Optional[str] = None) -> Path:
        """
        Resolves the authoritative writable data directory.
        Uses %LOCALAPPDATA%/FrigoGestionPro on Windows,
        or ~/.local/share/FrigoGestionPro on Linux/macOS.
        """
        if custom_dir:
            return Path(custom_dir).resolve()

        env_override = os.getenv("FRIGO_DATA_DIR")
        if env_override:
            return Path(env_override).resolve()

        if sys.platform == "win32":
            local_appdata = os.getenv("LOCALAPPDATA")
            if local_appdata:
                return Path(local_appdata) / self.APP_CODE
            return Path.home() / "AppData" / "Local" / self.APP_CODE
        elif sys.platform == "darwin":
            return Path.home() / "Library" / "Application Support" / self.APP_CODE
        else:
            xdg_data = os.getenv("XDG_DATA_HOME")
            if xdg_data:
                return Path(xdg_data) / self.APP_CODE
            return Path.home() / ".local" / "share" / self.APP_CODE

    def _ensure_directories(self) -> None:
        """Creates required app directories if they do not exist."""
        for directory in [
            self.data_dir,
            self.database_dir,
            self.logs_dir,
            self.backups_dir,
            self.exports_dir,
            self.temp_dir,
        ]:
            directory.mkdir(parents=True, exist_ok=True)

    def ensure_directories(self) -> None:
        """Public idempotent alias used by the desktop application bootstrap."""
        self._ensure_directories()

    @property
    def data_dir(self) -> Path:
        return self._data_dir

    @property
    def database_dir(self) -> Path:
        return self.data_dir / "database"

    @property
    def database_path(self) -> Path:
        return self.database_dir / "frigo_gestion_pro.db"

    @property
    def database_url(self) -> str:
        # SQLite URL format
        db_path = str(self.database_path.as_posix())
        return f"sqlite:///{db_path}"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def main_log_file(self) -> Path:
        return self.logs_dir / "app.log"

    @property
    def backups_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def backup_dir(self) -> Path:
        """Alias for backups_dir for backward and forward compatibility."""
        return self.backups_dir

    @property
    def db_path(self) -> Path:
        """Alias for database_path for backward and forward compatibility."""
        return self.database_path

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def temp_dir(self) -> Path:
        return self.data_dir / "temp"

    @property
    def license_file_path(self) -> Path:
        return self.data_dir / "license.key"


class _SystemSettings:
    """Backward-compatible constants used by the desktop entry point."""
    APP_NAME = AppConfig.APP_NAME
    APP_VERSION = AppConfig.VERSION


# Backward-compatible public name expected by older packaged entry points.
SYSTEM_SETTINGS = _SystemSettings()


_global_config: Optional[AppConfig] = None


def get_app_config(base_data_dir: Optional[str] = None) -> AppConfig:
    global _global_config
    if _global_config is None or base_data_dir is not None:
        _global_config = AppConfig(base_data_dir)
    return _global_config


APP_PATHS = get_app_config()
