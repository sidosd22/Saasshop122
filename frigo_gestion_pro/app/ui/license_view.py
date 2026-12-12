"""
Software Licensing & Machine Fingerprint Activation View
"""
from datetime import datetime, timezone
from typing import Optional
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.services.license_service import LicenseService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader


# Translation key; the translator fills in {edition} and {company}.
ACTIVATION_SUCCESS_MESSAGE = "Félicitations ! Votre licence Frigo Gestion Pro ({edition}) est désormais activée pour {company}."


class LicenseView(QWidget):
    """Machine Hardware ID Extraction, License Status & Key Activation."""

    # Emitted after a key was activated, so a dialog hosting this view can close.
    activated = Signal()

    def __init__(self, license_service: LicenseService, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.license_service = license_service
        self.translator = get_translator()

        self._setup_ui()
        self.refresh_status()
        self._status_timer = QTimer(self)
        self._status_timer.setInterval(60_000)
        self._status_timer.timeout.connect(self.refresh_status)
        self._status_timer.start()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_license"),
            subtitle=self.translator.translate_text("Identification machine matérielle, activation cryptographique Ed25519 et statut de licence"),
        )
        layout.addWidget(self.header)

        card = QFrame()
        card.setObjectName("cardContainer")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(24, 24, 24, 24)
        c_layout.setSpacing(16)

        # 1. Hardware ID Section
        grp_hw = QGroupBox(self.translator.translate_text("1. Identifiant Machine Unique (Empreinte Matérielle)"))
        gh_l = QVBoxLayout(grp_hw)
        gh_l.setSpacing(8)

        gh_l.addWidget(QLabel(self.translator.translate_text("Transmettez cet identifiant machine unique à votre fournisseur pour obtenir votre clé :")))

        hw_row = QHBoxLayout()
        self.txt_machine_id = QLineEdit(self.license_service.get_machine_id())
        self.txt_machine_id.setReadOnly(True)
        self.txt_machine_id.setStyleSheet("font-family: monospace; font-size: 13px; font-weight: bold; color: #FFFFFF; background-color: #0B2947; border: 2px solid #45D6E2; border-radius: 7px; padding: 8px 10px;")
        hw_row.addWidget(self.txt_machine_id)

        btn_copy = QPushButton(self.translator.translate_text("Copier Empreinte"))
        btn_copy.setObjectName("btnSecondary")
        btn_copy.clicked.connect(self._copy_machine_id)
        hw_row.addWidget(btn_copy)
        gh_l.addLayout(hw_row)

        c_layout.addWidget(grp_hw)

        # 2. License Status Section
        grp_st = QGroupBox(self.translator.translate_text("2. État Actuel de la Licence Logicielle"))
        gs_form = QFormLayout(grp_st)
        gs_form.setSpacing(10)

        self.lbl_status = QLabel(self.translator.translate_text("Vérification en cours..."))
        self.lbl_status.setStyleSheet("font-size: 14px; font-weight: bold;")
        gs_form.addRow(self.translator.translate_text("Statut:"), self.lbl_status)

        self.lbl_edition = QLabel("-")
        gs_form.addRow(self.translator.translate_text("Édition:"), self.lbl_edition)

        self.lbl_client = QLabel("-")
        gs_form.addRow(self.translator.translate_text("Titulaire / Entreprise:"), self.lbl_client)

        self.lbl_expires = QLabel("-")
        gs_form.addRow(self.translator.translate_text("Date d'Expiration:"), self.lbl_expires)

        self.lbl_remaining = QLabel("-")
        gs_form.addRow(self.translator.translate_text("Durée restante:"), self.lbl_remaining)

        c_layout.addWidget(grp_st)

        # 3. Activation Section
        grp_act = QGroupBox(self.translator.translate_text("3. Activer une Nouvelle Clé de Licence"))
        ga_l = QVBoxLayout(grp_act)
        ga_l.setSpacing(8)

        ga_l.addWidget(QLabel(self.translator.translate_text("Collez le bloc cryptographique complet de votre clé de licence ci-dessous :")))

        self.txt_license_key = QTextEdit()
        self.txt_license_key.setPlaceholderText(self.translator.translate_text("FRIGO-LIC-eyJjdXN0b21lcl9uYW1lIjoiLi4u..."))
        self.txt_license_key.setFixedHeight(90)
        self.txt_license_key.setStyleSheet("font-family: monospace; font-size: 12px; color: #FFFFFF; background-color: #0B2947; border: 2px solid #45D6E2; border-radius: 7px; padding: 8px 10px;")
        ga_l.addWidget(self.txt_license_key)

        btn_activate = QPushButton(self.translator.translate_text("Activer la Licence"))
        btn_activate.setObjectName("btnSuccess")
        btn_activate.clicked.connect(self._activate_license)
        ga_l.addWidget(btn_activate)

        c_layout.addWidget(grp_act)
        c_layout.addStretch()

        layout.addWidget(card)

    def refresh_status(self):
        info = self.license_service.get_current_license()
        if info is not None and bool(getattr(info, "is_valid", False)):
            self.lbl_status.setText(self.translator.get("✓ LICENCE OFFICIELLE ACTIVE"))
            self.lbl_status.setStyleSheet("font-size: 14px; font-weight: bold; color: #059669;")
            # Older license records may expose features as a list; newer records may use a dict.
            features = getattr(info, "features", None)
            tier = features.get("tier", "Standard") if isinstance(features, dict) else "Standard"
            self.lbl_edition.setText(f"{getattr(info, 'edition', 'Standard')} ({tier})")
            self.lbl_client.setText(
                f"{getattr(info, 'company_name', '')} ({getattr(info, 'customer_name', '')})"
            )
            expires_at = getattr(info, 'expires_at', None)
            self.lbl_expires.setText(str(expires_at) if expires_at else self.translator.get("Illimitée"))
            if expires_at:
                now = datetime.now(timezone.utc).replace(tzinfo=None)
                expiry = expires_at.replace(tzinfo=None) if getattr(expires_at, "tzinfo", None) else expires_at
                remaining_seconds = max(0, int((expiry - now).total_seconds()))
                remaining_days, remainder = divmod(remaining_seconds, 86400)
                remaining_hours = remainder // 3600
                self.lbl_remaining.setText(f"{remaining_days} jours, {remaining_hours} heures")
            else:
                self.lbl_remaining.setText(self.translator.get("Illimitée"))
        else:
            self.lbl_status.setText(self.translator.get("⚠ LICENCE INACTIVE"))
            self.lbl_status.setStyleSheet("font-size: 14px; font-weight: bold; color: #DC2626;")
            self.lbl_edition.setText(self.translator.get("Activation requise"))
            self.lbl_client.setText(self.translator.get("Aucune licence active"))
            self.lbl_expires.setText("-")
            self.lbl_remaining.setText("-")

    def _copy_machine_id(self):
        QApplication.clipboard().setText(self.txt_machine_id.text())
        QMessageBox.information(self, self.translator.get("Copié"), self.translator.get("Identifiant machine copié dans le presse-papiers !"))

    def _activate_license(self):
        key_text = self.txt_license_key.toPlainText().strip()
        if not key_text:
            QMessageBox.warning(self, self.translator.get("Validation"), self.translator.get("Veuillez coller votre clé de licence."))
            return

        try:
            info = self.license_service.activate_license(key_text, operator_username="ADMIN")
            self.refresh_status()
            QMessageBox.information(
                self,
                self.translator.get("Licence Validée"),
                self.translator.get(ACTIVATION_SUCCESS_MESSAGE, edition=info.edition, company=info.company_name),
            )
            self.txt_license_key.clear()
            self.activated.emit()
        except Exception as err:
            QMessageBox.critical(self, self.translator.get("Erreur d'Activation"), str(err))
