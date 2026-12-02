"""
Frigo Gestion Pro - Main Application Entry Point
"""
import sys
from frigo_gestion_pro.app.config.settings import APP_PATHS, SYSTEM_SETTINGS
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.services.auth_service import AuthService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.licensing.manager import LicenseManager
from frigo_gestion_pro.app.licensing.validator import LicenseValidationError
from frigo_gestion_pro.app.utils.logger import logger
from frigo_gestion_pro.app.utils.assets import asset_path


def can_launch_application(license_manager=None) -> bool:
    """Return True only when a valid cryptographic license is installed.

    FrigoManager is a paid/offline product: there is no automatic trial or
    free evaluation path. License activation itself remains available so the
    customer can activate the product before entering the main application.
    """
    license_manager = license_manager or LicenseManager()
    return license_manager.is_license_valid()


def run_desktop_app():
    """Bootstraps PySide6 desktop runtime, database layer, authentication and main shell."""
    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
    from frigo_gestion_pro.app.ui.login_dialog import LoginDialog
    from frigo_gestion_pro.app.ui.main_window import MainWindow
    from frigo_gestion_pro.app.ui.styles import GLOBAL_STYLESHEET
    # Ensure system directories exist
    APP_PATHS.ensure_directories()

    # Create PySide6 Application
    app = QApplication(sys.argv)
    app.setApplicationName(SYSTEM_SETTINGS.APP_NAME)
    app.setApplicationVersion(SYSTEM_SETTINGS.APP_VERSION)
    app.setOrganizationName("FrigoManager")
    app.setWindowIcon(QIcon(asset_path("frigo_manager.ico")))

    # Set base font
    font = QFont("Segoe UI", 10)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)

    # Apply centralized enterprise stylesheet
    app.setStyleSheet(GLOBAL_STYLESHEET)

    logger.info("Initializing database connection and schema...")
    db_manager = DatabaseManager()
    db_manager.create_all_tables()

    auth_service = AuthService(db_manager)
    auth_service.sync_permission_catalog()
    settings_service = SettingsService(db_manager)
    translator = get_translator()

    # Load active language preference
    lang = settings_service.get_active_language()
    translator.set_language(lang)

    from frigo_gestion_pro.app.ui.message_localization import install as install_message_localization
    install_message_localization(translator)

    # Launch Authentication or First-Run Setup Wizard
    login_dlg = LoginDialog(
        auth_service=auth_service,
        settings_service=settings_service,
    )

    if login_dlg.exec() != QDialog.Accepted:
        logger.info("Application launch cancelled at login dialog.")
        sys.exit(0)

    authenticated_user = login_dlg.get_authenticated_user()
    if not authenticated_user:
        logger.error("Login accepted without authenticated user.")
        sys.exit(1)

    logger.info(f"User '{authenticated_user.username}' successfully authenticated. Launching main shell...")

    # Paid/offline product gate: a valid cryptographic license is mandatory.
    license_manager = LicenseManager()
    if not can_launch_application(license_manager):
        QMessageBox.warning(
            None,
            translator.translate_text("Licence requise"),
            translator.translate_text("Aucune licence valide n'est activée. Veuillez activer votre licence pour utiliser FrigoManager."),
        )
        sys.exit(0)

    main_win = MainWindow(current_user=authenticated_user, db_manager=db_manager)
    main_win.showMaximized()

    sys.exit(app.exec())


if __name__ == "__main__":
    run_desktop_app()
