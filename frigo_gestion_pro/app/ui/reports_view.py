"""
Comprehensive Business Intelligence & Document Exports View
"""
import os
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.config.settings import APP_PATHS
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.services.report_service import ReportService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader


class ReportsView(QWidget):
    """Centralized Export & Business Intelligence Reporting Hub."""

    def __init__(
        self,
        report_service: ReportService,
        settings_service: SettingsService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.report_service = report_service
        self.settings_service = settings_service
        self.translator = get_translator()

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_reports"),
            subtitle=self.translator.translate_text("Centre d'édition et d'exportation des états comptables, bilans et inventaires"),
        )
        layout.addWidget(self.header)

        card = QFrame()
        card.setObjectName("cardContainer")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(24, 24, 24, 24)
        c_layout.setSpacing(20)

        grid = QGridLayout()
        grid.setSpacing(16)

        # 1. Inventory Export
        box_inv = QGroupBox(self.translator.translate_text("1. Inventaire & Stocks Physiques"))
        b_inv_l = QVBoxLayout(box_inv)
        b_inv_l.addWidget(QLabel(self.translator.translate_text("Génère un tableur Excel complet contenant tous les lots, chambres, tonnages et durées.")))
        btn_inv_excel = QPushButton(self.translator.translate_text("Exporter Inventaire Général (Excel .xlsx)"))
        btn_inv_excel.setObjectName("btnSecondary")
        btn_inv_excel.clicked.connect(self._export_inventory_excel)
        b_inv_l.addWidget(btn_inv_excel)
        grid.addWidget(box_inv, 0, 0)

        # 2. Accounting Statement PDF
        box_acc = QGroupBox(self.translator.translate_text("2. Bilan Financier & Chiffre d'Affaires"))
        b_acc_l = QVBoxLayout(box_acc)
        b_acc_l.addWidget(QLabel(self.translator.translate_text("Édite le bilan analytique officiel avec total facturé, TVA, charges et bénéfice net.")))
        btn_acc_pdf = QPushButton(self.translator.translate_text("Générer Bilan d'Exploitation (PDF)"))
        btn_acc_pdf.setObjectName("btnSecondary")
        btn_acc_pdf.clicked.connect(self._export_financial_pdf)
        b_acc_l.addWidget(btn_acc_pdf)
        grid.addWidget(box_acc, 0, 1)

        c_layout.addLayout(grid)
        c_layout.addStretch()
        layout.addWidget(card)

    def _export_inventory_excel(self):
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            self.translator.translate_text("Enregistrer Inventaire Excel"),
            os.path.join(str(APP_PATHS.exports_dir), "inventaire_global.xlsx"),
            "Excel Files (*.xlsx)",
        )
        if out_path:
            try:
                self.report_service.export_inventory_to_excel(out_path)
                QMessageBox.information(self, self.translator.translate_text("Succès"), f"{self.translator.translate_text('Inventaire exporté')}\n{out_path}")
            except Exception as err:
                QMessageBox.critical(self, self.translator.translate_text("Erreur"), str(err))

    def _export_financial_pdf(self):
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            self.translator.translate_text("Enregistrer Bilan Financier PDF"),
            os.path.join(str(APP_PATHS.exports_dir), "bilan_financier.pdf"),
            "PDF Files (*.pdf)",
        )
        if out_path:
            try:
                self.report_service.export_financial_statement_pdf(out_path)
                QMessageBox.information(self, self.translator.translate_text("Succès"), f"{self.translator.translate_text('Bilan généré')}:\n{out_path}")
            except Exception as err:
                QMessageBox.critical(self, self.translator.translate_text("Erreur"), str(err))
