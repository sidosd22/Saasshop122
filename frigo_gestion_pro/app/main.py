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


def ensure_licence_before_login(is_licensed, show_activation) -> bool:
    """Return True once a valid licence is installed.

    A new customer has no licence yet, and the machine ID needed to request one
    is shown only on the activation screen. Activation therefore has to be
    reachable before the login: when no valid licence is installed,
    ``show_activation`` opens that screen, and the check is repeated after it closes.
    """
    if is_licensed():
        return True
    logger.info("No valid licence installed: opening the activation screen before login.")
    show_activation()
    return is_licensed()


def _show_activation_dialog(db_manager, translator) -> None:
    """Shows the licence screen (machine ID and key input) as a modal dialog.

    The dialog closes by itself once a key has been activated.
    """
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QVBoxLayout
    from frigo_gestion_pro.app.services.license_service import LicenseService
    from frigo_gestion_pro.app.ui.license_view import LicenseView

    dialog = QDialog()
    dialog.setWindowTitle(translator.translate_text("Licence requise"))
    dialog.setMinimumWidth(760)
    layout = QVBoxLayout(dialog)
    license_view = LicenseView(LicenseService(db_manager), dialog)
    license_view.activated.connect(dialog.accept)
    layout.addWidget(license_view)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.button(QDialogButtonBox.StandardButton.Close).setText(translator.translate_text("Fermer"))
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    dialog.exec()


def _refuse_launch_without_licence(translator) -> None:
    """Explains that no valid licence is installed, then closes the application."""
    from PySide6.QtWidgets import QMessageBox

    QMessageBox.warning(
        None,
        translator.translate_text("Licence requise"),
        translator.translate_text("Aucune licence valide n'est activée. Veuillez activer votre licence pour utiliser FrigoManager."),
    )
    sys.exit(0)


def run_desktop_app():
    """Bootstraps PySide6 desktop runtime, database layer, authentication and main shell."""
    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import QApplication, QDialog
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

    # Paid/offline product: a valid licence is required. The activation screen
    # comes before the login, because a new customer needs the machine ID shown there.
    license_manager = LicenseManager()
    if not ensure_licence_before_login(
        is_licensed=lambda: can_launch_application(license_manager),
        show_activation=lambda: _show_activation_dialog(db_manager, translator),
    ):
        _refuse_launch_without_licence(translator)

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

    # Second licence check, in case the licence was removed during the login.
    if not can_launch_application(license_manager):
        _refuse_launch_without_licence(translator)

    main_win = MainWindow(current_user=authenticated_user, db_manager=db_manager)
    main_win.showMaximized()

    sys.exit(app.exec())


if __name__ == "__main__":
    run_desktop_app()
