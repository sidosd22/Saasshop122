"""
Authentication Dialog & First-Run Multi-Country Initial Setup Wizard
"""
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.config.countries import CountryRegistry
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.user import User
from frigo_gestion_pro.app.services.auth_service import AuthService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.utils.logger import logger
from frigo_gestion_pro.app.utils.assets import asset_path


from frigo_gestion_pro.app.config.countries import localized_country_name


class LoginDialog(QDialog):
    """
    Login dialog window with support for system first-time setup wizard
    and runtime multilingual switching (FR / AR / EN).
    """

    def __init__(
        self,
        auth_service: AuthService,
        settings_service: SettingsService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.auth_service = auth_service
        self.settings_service = settings_service
        self.translator = get_translator()
        self.authenticated_user: Optional[User] = None

        self.setWindowTitle(self.translator.translate_text("Frigo Manager - Connexion / تسجيل الدخول"))
        self.setWindowIcon(QIcon(asset_path("frigo_manager.ico")))
        self.setFixedSize(500, 600)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._setup_ui()
        self._check_initial_state()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(16)

        # Header Branding
        header_frame = QFrame()
        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(4)

        self.lbl_brand = QLabel()
        self.lbl_brand.setAlignment(Qt.AlignCenter)
        self.lbl_brand.setMinimumHeight(105)
        self.lbl_brand.setStyleSheet("background: transparent;")
        logo = QPixmap(asset_path("frigo_manager_logo_dark.png"))
        if not logo.isNull():
            self.lbl_brand.setPixmap(logo.scaled(360, 108, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        header_layout.addWidget(self.lbl_brand)

        self.lbl_tagline = QLabel(self.translator.get("tagline"))
        self.lbl_tagline.setAlignment(Qt.AlignCenter)
        self.lbl_tagline.setWordWrap(True)
        self.lbl_tagline.setStyleSheet("font-size: 11px; color: #64748B;")
        header_layout.addWidget(self.lbl_tagline)

        # Language Switcher
        lang_layout = QHBoxLayout()
        lang_layout.addStretch()
        self.btn_lang_fr = QPushButton(self.translator.translate_text("Français"))
        self.btn_lang_fr.setObjectName("btnSecondary")
        self.btn_lang_fr.setFixedHeight(26)
        self.btn_lang_fr.clicked.connect(lambda: self._switch_language("fr"))

        self.btn_lang_ar = QPushButton(self.translator.translate_text("العربية"))
        self.btn_lang_ar.setObjectName("btnSecondary")
        self.btn_lang_ar.setFixedSize(92, 34)
        self.btn_lang_ar.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.btn_lang_ar.setLayoutDirection(Qt.RightToLeft)
        self.btn_lang_ar.setStyleSheet("QPushButton#btnSecondary { background-color: #173A5B; color: #FFFFFF; border: 2px solid #45D6E2; border-radius: 7px; padding: 4px 10px; font-family: 'Segoe UI', 'Noto Sans Arabic'; font-size: 11px; font-weight: bold; } QPushButton#btnSecondary:hover { background-color: #235274; color: #FFFFFF; }")
        self.btn_lang_ar.clicked.connect(lambda: self._switch_language("ar"))

        self.btn_lang_en = QPushButton(self.translator.translate_text("English"))
        self.btn_lang_en.setObjectName("btnSecondary")
        self.btn_lang_en.setFixedHeight(26)
        self.btn_lang_en.clicked.connect(lambda: self._switch_language("en"))

        lang_layout.addWidget(self.btn_lang_fr)
        lang_layout.addWidget(self.btn_lang_ar)
        lang_layout.addWidget(self.btn_lang_en)
        lang_layout.addStretch()
        header_layout.addLayout(lang_layout)

        main_layout.addWidget(header_frame)

        # Stacked Pages: 0 = Standard Login, 1 = First-Run Initial Setup
        self.stack = QStackedWidget()
        self._build_login_page()
        self._build_setup_page()
        main_layout.addWidget(self.stack)

    def _build_login_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        self.lbl_login_heading = QLabel(self.translator.get("lbl_login_title"))
        self.lbl_login_heading.setStyleSheet("font-size: 14px; font-weight: bold; color: #E2E8F0;")
        layout.addWidget(self.lbl_login_heading)

        form = QFormLayout()
        form.setSpacing(10)

        self.txt_username = QLineEdit()
        self.txt_username.setPlaceholderText(self.translator.translate_text("ex: admin"))
        form.addRow(self.translator.get("lbl_username") + ":", self.txt_username)

        self.txt_password = QLineEdit()
        self.txt_password.setEchoMode(QLineEdit.Password)
        self.txt_password.setPlaceholderText("••••••••")
        form.addRow(self.translator.get("lbl_password") + ":", self.txt_password)

        layout.addLayout(form)

        self.lbl_error = QLabel("")
        self.lbl_error.setStyleSheet("color: #DC2626; font-size: 12px; font-weight: 500;")
        self.lbl_error.setWordWrap(True)
        self.lbl_error.setVisible(False)
        layout.addWidget(self.lbl_error)

        layout.addSpacing(10)

        self.btn_login = QPushButton(self.translator.get("btn_login"))
        self.btn_login.setFixedHeight(38)
        self.btn_login.clicked.connect(self._handle_login)
        self.txt_password.returnPressed.connect(self._handle_login)
        self.txt_username.returnPressed.connect(lambda: self.txt_password.setFocus())
        layout.addWidget(self.btn_login)

        layout.addStretch()
        self.stack.addWidget(page)

    def _build_setup_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        lbl_setup_title = QLabel(self.translator.translate_text("Initialisation du Système / تهيئة النظام"))
        lbl_setup_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #1E3A8A;")
        layout.addWidget(lbl_setup_title)

        lbl_desc = QLabel(self.translator.get("msg_setup_welcome"))
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet("font-size: 11px; color: #475569;")
        layout.addWidget(lbl_desc)

        form = QFormLayout()
        form.setSpacing(8)

        # Country Selection
        self.cb_setup_country = QComboBox()
        for c in CountryRegistry.get_all_countries():
            flag = {"DZ": "🇩🇿", "MA": "🇲🇦", "MR": "🇲🇷", "SN": "🇸🇳", "CI": "🇨🇮", "CM": "🇨🇲", "EG": "🇪🇬", "SA": "🇸🇦", "LY": "🇱🇾", "AE": "🇦🇪"}.get(c.code, "🌐")
            self.cb_setup_country.addItem(f"{flag} {localized_country_name(c)} ({c.currency_code})", c.code)
        form.addRow(self.translator.translate_text("Pays d'Implantation *:"), self.cb_setup_country)

        self.txt_setup_fullname = QLineEdit()
        self.txt_setup_fullname.setPlaceholderText(self.translator.translate_text("ex: Mohammed Benali"))
        form.addRow(self.translator.get("lbl_full_name") + " *:", self.txt_setup_fullname)

        self.txt_setup_username = QLineEdit()
        self.txt_setup_username.setPlaceholderText(self.translator.translate_text("ex: admin"))
        form.addRow(self.translator.get("lbl_username") + " *:", self.txt_setup_username)

        self.txt_setup_password = QLineEdit()
        self.txt_setup_password.setEchoMode(QLineEdit.Password)
        self.txt_setup_password.setPlaceholderText(self.translator.translate_text("Min. 8 caractères"))
        form.addRow(self.translator.get("lbl_password") + " *:", self.txt_setup_password)

        self.txt_setup_phone = QLineEdit()
        self.txt_setup_phone.setPlaceholderText("0550 00 00 00")
        form.addRow(self.translator.get("lbl_phone") + ":", self.txt_setup_phone)

        self.txt_setup_company = QLineEdit()
        self.txt_setup_company.setPlaceholderText(self.translator.translate_text("SARL FRIGO LOGISTIQUE"))
        form.addRow(self.translator.get("lbl_company_name") + " *:", self.txt_setup_company)

        layout.addLayout(form)

        self.btn_setup_finish = QPushButton(self.translator.get("btn_finish_setup"))
        self.btn_setup_finish.setObjectName("btnSuccess")
        self.btn_setup_finish.setFixedHeight(38)
        self.btn_setup_finish.clicked.connect(self._handle_setup)
        layout.addWidget(self.btn_setup_finish)

        layout.addStretch()
        self.stack.addWidget(page)

    def _check_initial_state(self):
        """If no user exists, switch automatically to setup page."""
        if not self.auth_service.has_users():
            self.stack.setCurrentIndex(1)
        else:
            self.stack.setCurrentIndex(0)
            self.txt_username.setFocus()

    def _switch_language(self, lang_code: str):
        self.translator.set_language(lang_code)
        self.settings_service.set_active_language(lang_code)
        # Refresh UI strings
        self.lbl_tagline.setText(self.translator.get("tagline"))
        self.lbl_login_heading.setText(self.translator.get("lbl_login_title"))
        self.btn_login.setText(self.translator.get("btn_login"))
        self.btn_setup_finish.setText(self.translator.get("btn_finish_setup"))
        if lang_code == "ar":
            self.setLayoutDirection(Qt.RightToLeft)
        else:
            self.setLayoutDirection(Qt.LeftToRight)

    def _handle_login(self):
        username = self.txt_username.text().strip()
        password = self.txt_password.text()

        if not username or not password:
            self.lbl_error.setText(self.translator.get("Veuillez renseigner l'identifiant et le mot de passe."))
            self.lbl_error.setVisible(True)
            return

        user = self.auth_service.authenticate(username, password)
        if user:
            self.authenticated_user = user
            self.accept()
        else:
            self.lbl_error.setText(self.translator.get("msg_login_invalid"))
            self.lbl_error.setVisible(True)
            self.txt_password.selectAll()
            self.txt_password.setFocus()

    def _handle_setup(self):
        country_code = self.cb_setup_country.currentData() or "DZ"
        fullname = self.txt_setup_fullname.text().strip()
        username = self.txt_setup_username.text().strip()
        password = self.txt_setup_password.text()
        phone = self.txt_setup_phone.text().strip()
        company = self.txt_setup_company.text().strip()

        if not fullname or not username or not password or not company:
            QMessageBox.warning(self, "Validation", "Veuillez remplir tous les champs obligatoires (*).")
            return

        if len(password) < 8:
            QMessageBox.warning(self, "Sécurité", "Le mot de passe doit comporter au moins 8 caractères.")
            return

        try:
            user = self.auth_service.register_initial_owner(
                username=username,
                password=password,
                full_name=fullname,
                phone=phone,
            )
            # Establish the owner's session context before the privileged
            # configuration writes below (settings are permission-gated).
            if self.auth_service.authenticate(username, password) is None:
                raise RuntimeError("Le compte propriétaire créé n'a pas pu être authentifié.")
            # Set chosen country and apply presets
            self.settings_service.set_country(country_code, apply_presets=True, operator_username=username)

            # Save company name and phone
            self.settings_service.save_setting("company_name", company, category="COMPANY")
            self.settings_service.save_setting("company_phone", phone, category="COMPANY")

            QMessageBox.information(
                self, "Succès", self.translator.get("msg_setup_success")
            )
            self.authenticated_user = user
            self.accept()
        except Exception as err:
            logger.error(f"Setup failure: {err}")
            QMessageBox.critical(self, "Erreur", f"Échec de l'initialisation: {err}")

    def get_authenticated_user(self) -> Optional[User]:
        """Returns the logged-in user instance."""
        return self.authenticated_user
