"""
Application Configuration, Multi-Country Profile, Taxes, and User Accounts Management View
"""
from typing import Any, Dict, List, Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.config.countries import (
    CountryConfig,
    CountryRegistry,
    LegalFieldDefinition,
)
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.user import UserRole
from frigo_gestion_pro.app.services.auth_service import AuthService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader


from frigo_gestion_pro.app.config.countries import localized_country_name


class AddCustomCountryDialog(QDialog):
    """Wizard for creating and registering a new country in the extensible registry."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.translator = get_translator()
        self.setWindowTitle(self.translator.translate_text("Ajouter un Nouveau Pays / Add Country"))
        self.setFixedSize(480, 480)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(8)

        self.txt_code = QLineEdit()
        self.txt_code.setPlaceholderText(self.translator.translate_text("ex: TN, QA, AE, ML, etc. (2 lettres)"))
        self.txt_code.setMaxLength(2)
        form.addRow(self.translator.translate_text("Code ISO (2 lettres) *:"), self.txt_code)

        self.txt_name_fr = QLineEdit()
        self.txt_name_fr.setPlaceholderText(self.translator.translate_text("ex: Mali"))
        form.addRow(self.translator.translate_text("Nom en Français *:"), self.txt_name_fr)

        self.txt_name_ar = QLineEdit()
        self.txt_name_ar.setPlaceholderText(self.translator.translate_text("ex: مالي"))
        form.addRow(self.translator.translate_text("Nom en Arabe:"), self.txt_name_ar)

        self.txt_name_en = QLineEdit()
        self.txt_name_en.setPlaceholderText(self.translator.translate_text("ex: Mali"))
        form.addRow(self.translator.translate_text("Nom en Anglais:"), self.txt_name_en)

        self.txt_currency_code = QLineEdit()
        self.txt_currency_code.setPlaceholderText(self.translator.translate_text("ex: XOF, USD, QAR"))
        form.addRow(self.translator.translate_text("Code Devise (ISO) *:"), self.txt_currency_code)

        self.txt_currency_sym_fr = QLineEdit()
        self.txt_currency_sym_fr.setPlaceholderText(self.translator.translate_text("ex: FCFA, $, QAR"))
        form.addRow(self.translator.translate_text("Symbole Monétaire (FR) *:"), self.txt_currency_sym_fr)

        self.txt_currency_sym_ar = QLineEdit()
        self.txt_currency_sym_ar.setPlaceholderText(self.translator.translate_text("ex: ف.سيا, ر.ق"))
        form.addRow(self.translator.translate_text("Symbole Monétaire (AR):"), self.txt_currency_sym_ar)

        self.sp_tax = QDoubleSpinBox()
        self.sp_tax.setRange(0.0, 100.0)
        self.sp_tax.setValue(0.0)
        self.sp_tax.setSuffix(" %")
        form.addRow(self.translator.translate_text("Taux de TVA indicatif:"), self.sp_tax)

        self.txt_tax_name = QLineEdit()
        self.txt_tax_name.setText(self.translator.get("TVA"))
        form.addRow(self.translator.translate_text("Intitulé Taxe:"), self.txt_tax_name)

        layout.addLayout(form)

        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Enregistrer le Pays"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

    def _validate(self):
        code = self.txt_code.text().strip().upper()
        name_fr = self.txt_name_fr.text().strip()
        cur_code = self.txt_currency_code.text().strip().upper()
        sym_fr = self.txt_currency_sym_fr.text().strip()

        if not code or len(code) != 2 or not name_fr or not cur_code or not sym_fr:
            QMessageBox.warning(self, "Validation", "Veuillez remplir tous les champs obligatoires (*).")
            return

        cfg = CountryConfig(
            code=code,
            name_fr=name_fr,
            name_ar=self.txt_name_ar.text().strip() or name_fr,
            name_en=self.txt_name_en.text().strip() or name_fr,
            currency_code=cur_code,
            currency_symbol_fr=sym_fr,
            currency_symbol_ar=self.txt_currency_sym_ar.text().strip() or sym_fr,
            currency_symbol_en=sym_fr,
            tax_name=self.txt_tax_name.text().strip() or "TVA",
            suggested_tax_rate=self.sp_tax.value(),
            invoice_prefix_format=f"FACT-{code}-{{YEAR}}-",
            is_custom=True,
        )
        CountryRegistry.register_country(cfg)
        # Persist custom country so it remains available after application restart.
        settings_service = getattr(self.parent(), "settings_service", None) if self.parent() else None
        if settings_service is not None:
            try:
                settings_service.save_custom_country(cfg, operator_username="ADMIN")
            except Exception as err:
                QMessageBox.critical(self, "Erreur", f"Impossible d'enregistrer le pays personnalisé : {err}")
                return
        self.accept()

    def get_country_code(self) -> str:
        return self.txt_code.text().strip().upper()


class AddUserDialog(QDialog):
    """Wizard for creating new operator or administrator accounts."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.translator = get_translator()
        self.setWindowTitle(self.translator.translate_text("Nouvel Utilisateur / مستخدم جديد"))
        self.setFixedSize(400, 360)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.txt_username = QLineEdit()
        self.txt_username.setPlaceholderText(self.translator.translate_text("Identifiant de connexion"))
        form.addRow(self.translator.translate_text("Identifiant *:"), self.txt_username)

        self.txt_password = QLineEdit()
        self.txt_password.setEchoMode(QLineEdit.Password)
        self.txt_password.setPlaceholderText(self.translator.translate_text("Mot de passe"))
        form.addRow(self.translator.translate_text("Mot de Passe *:"), self.txt_password)

        self.txt_fullname = QLineEdit()
        self.txt_fullname.setPlaceholderText(self.translator.translate_text("Nom et prénom"))
        form.addRow(self.translator.translate_text("Nom Complet *:"), self.txt_fullname)

        self.txt_phone = QLineEdit()
        self.txt_phone.setPlaceholderText("0550 00 00 00")
        form.addRow(self.translator.translate_text("Téléphone:"), self.txt_phone)

        self.cb_role = QComboBox()
        for r in UserRole:
            self.cb_role.addItem(r.value, r.value)
        form.addRow(self.translator.translate_text("Rôle / Permissions:"), self.cb_role)

        layout.addLayout(form)

        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Créer Utilisateur"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

    def _validate(self):
        if not self.txt_username.text().strip() or not self.txt_password.text() or not self.txt_fullname.text().strip():
            QMessageBox.warning(self, "Validation", "Veuillez remplir tous les champs obligatoires.")
            return
        if len(self.txt_password.text()) < 8:
            QMessageBox.warning(self, "Sécurité", "Le mot de passe doit comporter au moins 8 caractères.")
            return
        self.accept()

    def get_data(self):
        return {
            "username": self.txt_username.text().strip(),
            "password": self.txt_password.text(),
            "full_name": self.txt_fullname.text().strip(),
            "phone": self.txt_phone.text().strip(),
            "role": self.cb_role.currentText(),
        }


class ChangePasswordDialog(QDialog):
    """Wizard for updating an existing user password."""

    def __init__(self, username: str, parent=None):
        super().__init__(parent)
        self.translator = get_translator()
        self.username = username
        self.setWindowTitle(f"Changer Mot de Passe - {username}")
        self.setFixedSize(380, 200)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.txt_new_pwd = QLineEdit()
        self.txt_new_pwd.setEchoMode(QLineEdit.Password)
        self.txt_new_pwd.setPlaceholderText(self.translator.translate_text("Nouveau mot de passe (min 8 car.)"))
        form.addRow(self.translator.translate_text("Nouveau Mot de Passe:"), self.txt_new_pwd)

        self.txt_conf_pwd = QLineEdit()
        self.txt_conf_pwd.setEchoMode(QLineEdit.Password)
        self.txt_conf_pwd.setPlaceholderText(self.translator.translate_text("Confirmer le mot de passe"))
        form.addRow(self.translator.translate_text("Confirmation:"), self.txt_conf_pwd)

        layout.addLayout(form)

        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Modifier Mot de Passe"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

    def _validate(self):
        pwd = self.txt_new_pwd.text()
        conf = self.txt_conf_pwd.text()
        if not pwd or len(pwd) < 8:
            QMessageBox.warning(self, "Sécurité", "Le mot de passe doit comporter au moins 8 caractères.")
            return
        if pwd != conf:
            QMessageBox.warning(self, "Erreur", "Les mots de passe ne correspondent pas.")
            return
        self.accept()

    def get_password(self):
        return self.txt_new_pwd.text()


class SettingsView(QWidget):
    """Full Multi-Country Configuration, Tax Profile, Legal Mentions & Settings Panel."""

    def __init__(
        self,
        settings_service: SettingsService,
        auth_service: AuthService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.settings_service = settings_service
        self.auth_service = auth_service
        self.translator = get_translator()
        self._dynamic_legal_widgets: Dict[str, QLineEdit] = {}

        self._setup_ui()
        self.load_settings()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_settings"),
            subtitle="Configuration multi-pays, paramètres fiscaux, mentions légales et comptes utilisateurs",
            buttons=[
                ("Enregistrer tous les Paramètres", "success", self._save_all_settings),
            ],
        )
        layout.addWidget(self.header)

        # Tab Widget Container
        self.tabs = QTabWidget()
        self.tabs.setContentsMargins(20, 16, 20, 16)

        # =========================================================================
        # TAB 1: PAYS, RÉGION & DEVISES
        # =========================================================================
        tab_region = QWidget()
        t1_scroll = QScrollArea()
        t1_scroll.setWidgetResizable(True)
        t1_scroll.setFrameShape(QFrame.NoFrame)
        t1_container = QWidget()
        t1_layout = QVBoxLayout(t1_container)
        t1_layout.setContentsMargins(16, 16, 16, 16)
        t1_layout.setSpacing(14)

        # Group 1: Sélection du Pays
        grp_country = QGroupBox(self.translator.translate_text("1. Pays d'Implantation & Configuration Régionale"))
        g_c_form = QFormLayout(grp_country)
        g_c_form.setSpacing(10)

        c_row = QHBoxLayout()
        self.cb_country = QComboBox()
        self._populate_country_combo()
        self.cb_country.currentIndexChanged.connect(self._on_country_changed)
        c_row.addWidget(self.cb_country, 1)

        btn_add_country = QPushButton(self.translator.translate_text("+ Autre Pays..."))
        btn_add_country.setObjectName("btnSecondary")
        btn_add_country.clicked.connect(self._open_add_country_dialog)
        c_row.addWidget(btn_add_country)
        g_c_form.addRow(self.translator.translate_text("Pays / Territoire *:"), c_row)

        self.lbl_country_details = QLabel("")
        self.lbl_country_details.setStyleSheet("color: #4B5563; font-size: 11px;")
        g_c_form.addRow("", self.lbl_country_details)

        t1_layout.addWidget(grp_country)

        # Group 2: Devise Monétaire
        grp_currency = QGroupBox(self.translator.translate_text("2. Paramètres Monétaires & Symboles de Devise"))
        g_cur_form = QFormLayout(grp_currency)
        g_cur_form.setSpacing(10)

        self.txt_currency_code = QLineEdit()
        self.txt_currency_code.setPlaceholderText(self.translator.translate_text("ex: DZD, MAD, XOF, EGP, SAR"))
        g_cur_form.addRow(self.translator.translate_text("Code Devise (ISO 4217) *:"), self.txt_currency_code)

        self.txt_currency_sym_fr = QLineEdit()
        self.txt_currency_sym_fr.setPlaceholderText(self.translator.translate_text("ex: DA, DH, FCFA, MRU, EGP, SAR"))
        g_cur_form.addRow(self.translator.translate_text("Symbole en Français (ex: 10 000 DA) *:"), self.txt_currency_sym_fr)

        self.txt_currency_sym_ar = QLineEdit()
        self.txt_currency_sym_ar.setPlaceholderText(self.translator.translate_text("ex: د.ج, د.م., ف.سيا, ج.م, ر.س"))
        g_cur_form.addRow(self.translator.translate_text("Symbole en Arabe (ex: 10,000 د.ج):"), self.txt_currency_sym_ar)

        self.txt_currency_sym_en = QLineEdit()
        self.txt_currency_sym_en.setPlaceholderText(self.translator.translate_text("ex: DZD, MAD, FCFA, SAR"))
        g_cur_form.addRow(self.translator.translate_text("Symbole en Anglais (ex: 10,000 DZD):"), self.txt_currency_sym_en)

        t1_layout.addWidget(grp_currency)

        # Group 3: Formats & Langue
        grp_formats = QGroupBox(self.translator.translate_text("3. Langue de l'Interface & Formats des Nombres et Dates"))
        g_f_form = QFormLayout(grp_formats)
        g_f_form.setSpacing(10)

        self.cb_lang = QComboBox()
        self.cb_lang.addItem(self.translator.translate_text("Français (FR)"), "fr")
        self.cb_lang.addItem(self.translator.translate_text("العربية (AR)"), "ar")
        self.cb_lang.addItem(self.translator.translate_text("English (EN)"), "en")
        g_f_form.addRow(self.translator.translate_text("Langue Active du Système *:"), self.cb_lang)

        self.cb_date_format = QComboBox()
        self.cb_date_format.addItem(self.translator.translate_text("JJ/MM/AAAA (ex: 25/08/2026)"), "DD/MM/YYYY")
        self.cb_date_format.addItem(self.translator.translate_text("AAAA-MM-JJ (ex: 2026-08-25)"), "YYYY-MM-DD")
        self.cb_date_format.addItem(self.translator.translate_text("MM/JJ/AAAA (ex: 08/25/2026)"), "MM/DD/YYYY")
        g_f_form.addRow(self.translator.translate_text("Format d'Affichage des Dates:"), self.cb_date_format)

        self.cb_dec_sep = QComboBox()
        self.cb_dec_sep.addItem(self.translator.translate_text("Virgule ' , ' (ex: 1 250,50)"), ",")
        self.cb_dec_sep.addItem(self.translator.translate_text("Point ' . ' (ex: 1,250.50)"), ".")
        g_f_form.addRow(self.translator.translate_text("Séparateur Décimal:"), self.cb_dec_sep)

        self.cb_th_sep = QComboBox()
        self.cb_th_sep.addItem(self.translator.translate_text("Espace ' ' (ex: 1 250)"), " ")
        self.cb_th_sep.addItem(self.translator.translate_text("Virgule ' , ' (ex: 1,250)"), ",")
        self.cb_th_sep.addItem(self.translator.translate_text("Point ' . ' (ex: 1.250)"), ".")
        self.cb_th_sep.addItem(self.translator.translate_text("Aucun (ex: 1250)"), "")
        g_f_form.addRow(self.translator.translate_text("Séparateur des Milliers:"), self.cb_th_sep)

        self.txt_invoice_prefix = QLineEdit()
        self.txt_invoice_prefix.setPlaceholderText("ex: FACT-DZ-{YEAR}- ou FGP-{YEAR}-")
        g_f_form.addRow(self.translator.translate_text("Modèle de Numérotation Factures:"), self.txt_invoice_prefix)

        t1_layout.addWidget(grp_formats)
        t1_layout.addStretch()
        t1_scroll.setWidget(t1_container)

        tab_region_l = QVBoxLayout(tab_region)
        tab_region_l.setContentsMargins(0, 0, 0, 0)
        tab_region_l.addWidget(t1_scroll)
        self.tabs.addTab(tab_region, self.translator.translate_text("🌍 Pays & Devises"))

        # =========================================================================
        # TAB 2: FISCALITÉ & TVA
        # =========================================================================
        tab_tax = QWidget()
        t2_layout = QVBoxLayout(tab_tax)
        t2_layout.setContentsMargins(16, 16, 16, 16)
        t2_layout.setSpacing(14)

        # Fiscal Disclaimer Alert Box
        tax_alert_box = QFrame()
        tax_alert_box.setStyleSheet(
            "background-color: #FEF3C7; border: 1px solid #F59E0B; border-radius: 6px; padding: 12px;"
        )
        tal_l = QVBoxLayout(tax_alert_box)
        tal_l.setSpacing(6)

        lbl_alert_title = QLabel(self.translator.translate_text("⚠️ AVERTISSEMENT FISCAL IMPORTANT :"))
        lbl_alert_title.setStyleSheet("color: #92400E; font-weight: bold; font-size: 12px;")
        tal_l.addWidget(lbl_alert_title)

        self.lbl_tax_warning_desc = QLabel(
            self.translator.translate_text("Les taux de TVA et taxes ci-dessous sont renseignés à titre purement indicatif. "
            "Selon la législation fiscale de votre pays, votre régime (réel, agricole, exonération d'entrepôt frigorifique) "
            "et la loi de finances en vigueur, vous devez obligatoirement vérifier et ajuster ce taux avec votre comptable agréé.")
        )
        self.lbl_tax_warning_desc.setWordWrap(True)
        self.lbl_tax_warning_desc.setStyleSheet("color: #78350F; font-size: 11px; line-height: 1.4;")
        tal_l.addWidget(self.lbl_tax_warning_desc)
        t2_layout.addWidget(tax_alert_box)

        grp_tax_params = QGroupBox(self.translator.translate_text("Configuration de la Taxe / TVA"))
        gt_form = QFormLayout(grp_tax_params)
        gt_form.setSpacing(10)

        self.txt_tax_name = QLineEdit()
        self.txt_tax_name.setText(self.translator.get("TVA"))
        gt_form.addRow(self.translator.translate_text("Intitulé de la Taxe (ex: TVA, VAT, ضريبة القيمة المضافة) *:"), self.txt_tax_name)

        self.sp_def_tax = QDoubleSpinBox()
        self.sp_def_tax.setRange(0.0, 100.0)
        self.sp_def_tax.setDecimals(2)
        self.sp_def_tax.setSuffix(" %")
        gt_form.addRow(self.translator.translate_text("Taux de TVA / Taxe Applicable *:"), self.sp_def_tax)

        self.chk_tax_verified = QCheckBox(self.translator.translate_text("Ce taux a été vérifié et validé conformément aux lois fiscales locales"))
        self.chk_tax_verified.setStyleSheet("font-weight: bold; color: #1E3A8A;")
        gt_form.addRow("", self.chk_tax_verified)

        self.sp_def_freinte = QDoubleSpinBox()
        self.sp_def_freinte.setRange(0.0, 50.0)
        self.sp_def_freinte.setDecimals(2)
        self.sp_def_freinte.setSuffix(" %")
        gt_form.addRow(self.translator.translate_text("Taux de Freinte par Défaut (Perte de Poids):"), self.sp_def_freinte)

        t2_layout.addWidget(grp_tax_params)
        t2_layout.addStretch()
        self.tabs.addTab(tab_tax, self.translator.translate_text("📊 Fiscalité & TVA"))

        # =========================================================================
        # TAB 3: PROFIL ENTREPRISE & MENTIONS LÉGALES DYNAMIQUES
        # =========================================================================
        tab_company = QWidget()
        t3_scroll = QScrollArea()
        t3_scroll.setWidgetResizable(True)
        t3_scroll.setFrameShape(QFrame.NoFrame)
        t3_container = QWidget()
        t3_layout = QVBoxLayout(t3_container)
        t3_layout.setContentsMargins(16, 16, 16, 16)
        t3_layout.setSpacing(14)

        # General Company Info
        grp_comp_base = QGroupBox(self.translator.translate_text("Coordonnées Générales de l'Entreprise"))
        gcb_form = QFormLayout(grp_comp_base)
        gcb_form.setSpacing(10)

        self.txt_company_name = QLineEdit()
        gcb_form.addRow(self.translator.translate_text("Raison Sociale / Nom Entreprise *:"), self.txt_company_name)

        self.txt_company_address = QLineEdit()
        gcb_form.addRow(self.translator.translate_text("Adresse des Entrepôts / Siège:"), self.txt_company_address)

        self.txt_company_phone = QLineEdit()
        gcb_form.addRow(self.translator.translate_text("Téléphone:"), self.txt_company_phone)

        self.txt_company_email = QLineEdit()
        gcb_form.addRow(self.translator.translate_text("Email:"), self.txt_company_email)

        t3_layout.addWidget(grp_comp_base)

        # Dynamic Country Legal Fields
        self.grp_legal_dynamic = QGroupBox(self.translator.translate_text("Identifiants Légaux & Fiscaux Officiels (Documents & Factures)"))
        self.layout_legal_dynamic = QFormLayout(self.grp_legal_dynamic)
        self.layout_legal_dynamic.setSpacing(10)
        t3_layout.addWidget(self.grp_legal_dynamic)

        t3_layout.addStretch()
        t3_scroll.setWidget(t3_container)

        tab_company_l = QVBoxLayout(tab_company)
        tab_company_l.setContentsMargins(0, 0, 0, 0)
        tab_company_l.addWidget(t3_scroll)
        self.tabs.addTab(tab_company, self.translator.translate_text("🏢 Profil & Mentions Légales"))

        # =========================================================================
        # TAB 4: COMPTES UTILISATEURS & DROITS
        # =========================================================================
        tab_users = QWidget()
        t4_layout = QVBoxLayout(tab_users)
        t4_layout.setContentsMargins(16, 16, 16, 16)
        t4_layout.setSpacing(12)

        u_head = QHBoxLayout()
        u_head.addWidget(QLabel(self.translator.translate_text("<b>Comptes Utilisateurs & Droits d'Accès:</b>")))
        u_head.addStretch()

        btn_add_user = QPushButton(self.translator.translate_text("+ Nouvel Utilisateur"))
        btn_add_user.setObjectName("btnSuccess")
        btn_add_user.clicked.connect(self._open_add_user_dialog)
        u_head.addWidget(btn_add_user)
        t4_layout.addLayout(u_head)

        self.tbl_users = QTableWidget()
        self.tbl_users.setColumnCount(6)
        self.tbl_users.setHorizontalHeaderLabels([
            "Identifiant",
            self.translator.translate_text("Nom Complet"),
            self.translator.translate_text("Rôle"),
            self.translator.translate_text("Téléphone"),
            "Actif",
            self.translator.translate_text("Actions"),
        ])
        self.tbl_users.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_users.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.tbl_users.setEditTriggers(QTableWidget.NoEditTriggers)
        t4_layout.addWidget(self.tbl_users)

        self.tabs.addTab(tab_users, self.translator.translate_text("👥 Utilisateurs & Sécurité"))

        layout.addWidget(self.tabs)

    def _populate_country_combo(self):
        """Populates the country combo box from the CountryRegistry."""
        self.cb_country.blockSignals(True)
        self.cb_country.clear()
        countries = CountryRegistry.get_all_countries()
        for c in countries:
            flag = self._get_country_flag(c.code)
            label = f"{flag} {localized_country_name(c)} ({c.code}) - {c.currency_code}"
            self.cb_country.addItem(label, c.code)
        self.cb_country.blockSignals(False)

    def _get_country_flag(self, code: str) -> str:
        flags = {
            "DZ": "🇩🇿",
            "MA": "🇲🇦",
            "MR": "🇲🇷",
            "SN": "🇸🇳",
            "CI": "🇨🇮",
            "CM": "🇨🇲",
            "EG": "🇪🇬",
            "SA": "🇸🇦",
            "LY": "🇱🇾",
            "AE": "🇦🇪",
            "AE": "🇦🇪",
        }
        return flags.get(code.upper(), "🌐")

    def _on_country_changed(self, index: int):
        country_code = self.cb_country.currentData()
        if not country_code:
            return

        config = CountryRegistry.get_country(country_code)
        if not config:
            return

        # Set the recommended country language; the user can override it manually.
        if getattr(config, "default_language", None):
            lang_idx = self.cb_lang.findData(config.default_language)
            if lang_idx >= 0:
                self.cb_lang.setCurrentIndex(lang_idx)

        # Update country details description
        self.lbl_country_details.setText(
            f"Pays sélectionné: {config.name_fr} | Devise: {config.currency_code} ({config.currency_symbol_fr}) | Taux TVA indicatif: {config.suggested_tax_rate}%"
        )

        # Update default suggested values if changing
        self.txt_currency_code.setText(config.currency_code)
        self.txt_currency_sym_fr.setText(config.currency_symbol_fr)
        self.txt_currency_sym_ar.setText(config.currency_symbol_ar)
        self.txt_currency_sym_en.setText(config.currency_symbol_en)
        self.txt_tax_name.setText(config.tax_name)
        self.sp_def_tax.setValue(config.suggested_tax_rate)
        self.txt_invoice_prefix.setText(config.invoice_prefix_format)
        self._tax_disclaimer_raw = config.tax_disclaimer
        self.lbl_tax_warning_desc.setText(self.translator.translate_text(config.tax_disclaimer))

        # Refresh Dynamic Legal Fields for this country
        self._rebuild_dynamic_legal_fields(config)

    def _rebuild_dynamic_legal_fields(self, country_cfg: CountryConfig):
        """Clears and dynamically rebuilds the statutory identification fields."""
        # Clear existing dynamic fields in form layout
        while self.layout_legal_dynamic.rowCount() > 0:
            self.layout_legal_dynamic.removeRow(0)
        self._dynamic_legal_widgets.clear()

        # Build fields from country definition
        current_settings = self.settings_service.get_all_settings()

        if country_cfg.legal_fields:
            for lf in country_cfg.legal_fields:
                txt = QLineEdit()
                txt.setPlaceholderText(lf.placeholder)
                existing_val = current_settings.get(lf.key, "")
                txt.setText(existing_val)
                label_text = f"{lf.label_fr}:"
                self.layout_legal_dynamic.addRow(label_text, txt)
                self._dynamic_legal_widgets[lf.key] = txt
        else:
            # Fallback generic fields
            for key, label, pl in [
                ("company_rc", "Registre du Commerce (RC)", "ex: 123456"),
                ("company_nif", "Identifiant Fiscal / NIF", "ex: 000123456"),
                ("company_legal_extra", "Autre Mention Légale", "ex: Numéro TVA / Patente"),
            ]:
                txt = QLineEdit()
                txt.setPlaceholderText(pl)
                txt.setText(current_settings.get(key, ""))
                self.layout_legal_dynamic.addRow(f"{label}:", txt)
                self._dynamic_legal_widgets[key] = txt

    def load_settings(self):
        """Loads all persistent key-values into UI controls."""
        settings = self.settings_service.get_all_settings()
        country_code = settings.get("country_code", "DZ")

        # Select Country in combo
        idx = self.cb_country.findData(country_code)
        if idx >= 0:
            self.cb_country.blockSignals(True)
            self.cb_country.setCurrentIndex(idx)
            self.cb_country.blockSignals(False)

        cfg = CountryRegistry.get_country(country_code)
        self.lbl_country_details.setText(
            f"Pays sélectionné: {cfg.name_fr} | Devise: {settings.get('currency_code', cfg.currency_code)} | Taux TVA: {settings.get('default_tax_rate', str(cfg.suggested_tax_rate))}%"
        )

        # Monetary fields
        self.txt_currency_code.setText(settings.get("currency_code", cfg.currency_code))
        self.txt_currency_sym_fr.setText(settings.get("currency_symbol_fr", cfg.currency_symbol_fr))
        self.txt_currency_sym_ar.setText(settings.get("currency_symbol_ar", cfg.currency_symbol_ar))
        self.txt_currency_sym_en.setText(settings.get("currency_symbol_en", cfg.currency_symbol_en))

        # Format & Language
        cur_lang = settings.get("active_language", "fr")
        l_idx = self.cb_lang.findData(cur_lang)
        if l_idx >= 0:
            self.cb_lang.setCurrentIndex(l_idx)

        dt_fmt = settings.get("date_format", "DD/MM/YYYY")
        d_idx = self.cb_date_format.findData(dt_fmt)
        if d_idx >= 0:
            self.cb_date_format.setCurrentIndex(d_idx)

        dec_sep = settings.get("decimal_separator", ",")
        dec_idx = self.cb_dec_sep.findData(dec_sep)
        if dec_idx >= 0:
            self.cb_dec_sep.setCurrentIndex(dec_idx)

        th_sep = settings.get("thousands_separator", " ")
        th_idx = self.cb_th_sep.findData(th_sep)
        if th_idx >= 0:
            self.cb_th_sep.setCurrentIndex(th_idx)

        self.txt_invoice_prefix.setText(settings.get("invoice_prefix_format", cfg.invoice_prefix_format))

        # Tax Settings
        self.txt_tax_name.setText(settings.get("tax_name", cfg.tax_name))
        try:
            self.sp_def_tax.setValue(float(settings.get("default_tax_rate", str(cfg.suggested_tax_rate))))
            self.sp_def_freinte.setValue(float(settings.get("default_freinte_rate", "2.0")))
        except ValueError:
            pass

        self.chk_tax_verified.setChecked(settings.get("tax_verified_locally", "false").lower() in ("true", "1", "yes"))
        self._tax_disclaimer_raw = settings.get("tax_disclaimer", cfg.tax_disclaimer)
        self.lbl_tax_warning_desc.setText(self.translator.translate_text(self._tax_disclaimer_raw))

        # Company Info
        self.txt_company_name.setText(settings.get("company_name", ""))
        self.txt_company_address.setText(settings.get("company_address", ""))
        self.txt_company_phone.setText(settings.get("company_phone", ""))
        self.txt_company_email.setText(settings.get("company_email", ""))

        # Dynamic Legal Fields
        self._rebuild_dynamic_legal_fields(cfg)

        self._refresh_users_table()

    def _save_all_settings(self):
        try:
            country_code = self.cb_country.currentData() or "DZ"
            cfg = CountryRegistry.get_country(country_code)

            bulk_updates: Dict[str, str] = {
                "country_code": country_code,
                "country_name": cfg.name_fr,
                "currency_code": self.txt_currency_code.text().strip().upper() or cfg.currency_code,
                "currency_symbol_fr": self.txt_currency_sym_fr.text().strip() or cfg.currency_symbol_fr,
                "currency_symbol_ar": self.txt_currency_sym_ar.text().strip() or cfg.currency_symbol_ar,
                "currency_symbol_en": self.txt_currency_sym_en.text().strip() or cfg.currency_symbol_en,
                "active_language": self.cb_lang.currentData() or "fr",
                "date_format": self.cb_date_format.currentData() or "DD/MM/YYYY",
                "decimal_separator": self.cb_dec_sep.currentData() or ",",
                "thousands_separator": self.cb_th_sep.currentData() if self.cb_th_sep.currentData() is not None else " ",
                "invoice_prefix_format": self.txt_invoice_prefix.text().strip() or cfg.invoice_prefix_format,
                "tax_name": self.txt_tax_name.text().strip() or "TVA",
                "default_tax_rate": str(self.sp_def_tax.value()),
                "tax_verified_locally": "true" if self.chk_tax_verified.isChecked() else "false",
                "tax_disclaimer": getattr(self, "_tax_disclaimer_raw", self.lbl_tax_warning_desc.text()),
                "default_freinte_rate": str(self.sp_def_freinte.value()),
                "company_name": self.txt_company_name.text().strip(),
                "company_address": self.txt_company_address.text().strip(),
                "company_phone": self.txt_company_phone.text().strip(),
                "company_email": self.txt_company_email.text().strip(),
            }

            # Save dynamic statutory legal fields
            for key, widget in self._dynamic_legal_widgets.items():
                bulk_updates[key] = widget.text().strip()

            self.settings_service.save_admin_settings(bulk_updates, category="GENERAL", operator_username="ADMIN")

            # Update active language in translator
            selected_lang = self.cb_lang.currentData() or "fr"
            self.translator.set_language(selected_lang)

            QMessageBox.information(
                self,
                self.translator.translate_text("Succès"),
                self.translator.translate_text("Toutes les configurations (Pays, Devises, Fiscalité, Mentions légales) ont été enregistrées avec succès !"),
            )
        except Exception as err:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la sauvegarde: {err}")

    def _open_add_country_dialog(self):
        dlg = AddCustomCountryDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            new_code = dlg.get_country_code()
            self._populate_country_combo()
            idx = self.cb_country.findData(new_code)
            if idx >= 0:
                self.cb_country.setCurrentIndex(idx)
            QMessageBox.information(
                self, "Pays Ajouté", f"Le pays '{new_code}' a été ajouté avec succès à la liste !"
            )

    def _refresh_users_table(self):
        users = self.auth_service.get_all_users()
        self.tbl_users.setRowCount(len(users))

        for row, u in enumerate(users):
            self.tbl_users.setItem(row, 0, QTableWidgetItem(u.username))
            self.tbl_users.setItem(row, 1, QTableWidgetItem(u.full_name or "-"))
            self.tbl_users.setItem(row, 2, QTableWidgetItem(u.role))
            self.tbl_users.setItem(row, 3, QTableWidgetItem(u.phone or "-"))
            self.tbl_users.setItem(row, 4, QTableWidgetItem(self.translator.translate_text("Oui") if u.is_active else "Non"))

            act_w = QWidget()
            act_l = QHBoxLayout(act_w)
            act_l.setContentsMargins(4, 2, 4, 2)
            act_l.setSpacing(4)

            btn_pwd = QPushButton(self.translator.translate_text("Mot de passe"))
            btn_pwd.setObjectName("btnSecondary")
            btn_pwd.clicked.connect(lambda _, uname=u.username: self._open_change_pwd_dialog(uname))

            btn_del = QPushButton(self.translator.translate_text("Désactiver"))
            btn_del.setObjectName("btnDanger")
            btn_del.clicked.connect(lambda _, u_id=u.id: self._deactivate_user(u_id))

            act_l.addWidget(btn_pwd)
            act_l.addWidget(btn_del)
            self.tbl_users.setCellWidget(row, 5, act_w)

    def _open_add_user_dialog(self):
        dlg = AddUserDialog(parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.auth_service.create_user(
                    username=data["username"],
                    password=data["password"],
                    full_name=data["full_name"],
                    role_codes=[data["role"]],
                    phone=data["phone"],
                )
                self._refresh_users_table()
                QMessageBox.information(self, "Succès", f"Utilisateur '{data['username']}' créé avec succès.")
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _open_change_pwd_dialog(self, username: str):
        dlg = ChangePasswordDialog(username=username, parent=self)
        if dlg.exec() == QDialog.Accepted:
            new_pwd = dlg.get_password()
            try:
                self.auth_service.change_password(username=username, new_password=new_pwd, operator_username="ADMIN")
                QMessageBox.information(self, "Succès", f"Mot de passe de '{username}' mis à jour.")
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _deactivate_user(self, user_id: int):
        reply = QMessageBox.question(
            self, "Confirmation", "Désactiver cet utilisateur ?", QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                self.auth_service.deactivate_user(user_id, operator_username="ADMIN")
                self._refresh_users_table()
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))
