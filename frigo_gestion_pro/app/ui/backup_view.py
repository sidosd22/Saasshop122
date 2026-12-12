"""
Database Backup and Restoration Management View
"""
from pathlib import Path
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.services.backup_service import BackupService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader


class BackupView(QWidget):
    """Automated & Manual SQLite Database Snapshots and Disaster Recovery."""

    def __init__(self, backup_service: BackupService, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.backup_service = backup_service
        self.translator = get_translator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_backup"),
            subtitle="Sauvegardes sécurisées de la base de données, vérification d'intégrité SHA-256 et restauration",
            buttons=[
                ("Restaurer depuis Fichier...", "danger", self._restore_custom_backup),
                (self.translator.translate_text("+ Créer une Sauvegarde Maintenant"), "success", self._create_backup_now),
            ],
        )
        layout.addWidget(self.header)

        card = QFrame()
        card.setObjectName("cardContainer")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(20, 16, 20, 16)
        c_layout.setSpacing(12)

        lbl_tbl = QLabel(self.translator.translate_text("<b>Historique des Sauvegardes Locales Disponibles:</b>"))
        c_layout.addWidget(lbl_tbl)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            self.translator.translate_text("Date & Heure"),
            self.translator.translate_text("Nom du Fichier"),
            "Taille",
            "Empreinte SHA-256",
            self.translator.translate_text("Opérateur"),
            self.translator.translate_text("Actions"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        records = self.backup_service.get_backup_history()
        self.table.setRowCount(len(records))

        for row, rec in enumerate(records):
            time_str = rec.created_at.strftime("%Y-%m-%d %H:%M:%S")
            self.table.setItem(row, 0, QTableWidgetItem(time_str))
            self.table.setItem(row, 1, QTableWidgetItem(rec.filename))
            self.table.setItem(row, 2, QTableWidgetItem(f"{rec.file_size_bytes / 1024:.1f} KB"))
            self.table.setItem(row, 3, QTableWidgetItem(rec.checksum_sha256[:16] + "..."))
            self.table.setItem(row, 4, QTableWidgetItem(rec.created_by))

            btn_rest = QPushButton(self.translator.translate_text("Restaurer"))
            btn_rest.setObjectName("btnDanger")
            btn_rest.clicked.connect(lambda _, fp=rec.file_path: self._restore_specific_file(fp))
            self.table.setCellWidget(row, 5, btn_rest)

    def _create_backup_now(self):
        try:
            record = self.backup_service.create_backup(operator_username="ADMIN")
            self.refresh_data()
            QMessageBox.information(
                self,
                self.translator.translate_text("Sauvegarde Réussie"),
                f"Copie de sécurité créée avec succès !\nFichier: {record.filename}\nEmpreinte SHA-256: {record.checksum_sha256[:16]}...",
            )
        except Exception as err:
            QMessageBox.critical(self, "Erreur", str(err))

    def _restore_specific_file(self, file_path_str: str):
        p = Path(file_path_str)
        if not p.exists():
            QMessageBox.critical(self, "Erreur", "Fichier de sauvegarde introuvable sur le disque.")
            return

        reply = QMessageBox.warning(
            self,
            "Restauration Critique",
            f"Êtes-vous absolument certain de vouloir restaurer la base depuis ce point de sauvegarde ?\n({p.name})\n\nUne copie instantanée de secours sera automatiquement créée avant la restauration.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            try:
                self.backup_service.restore_backup(p, operator_username="ADMIN")
                QMessageBox.information(
                    self,
                    self.translator.translate_text("Restauration Terminée"),
                    self.translator.translate_text("La base de données a été restaurée avec succès.\nL'application va se rafraîchir."),
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, "Erreur Restauration", str(err))

    def _restore_custom_backup(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Sélectionner un fichier de sauvegarde", "", "Fichiers Base de Données (*.db *.sqlite)"
        )
        if file_path:
            self._restore_specific_file(file_path)
