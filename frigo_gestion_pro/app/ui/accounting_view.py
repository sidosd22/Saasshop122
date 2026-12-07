"""Accounting dashboard view backed by the real financial engine."""
import os
from datetime import date
from typing import Optional

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QDateEdit,
)

from frigo_gestion_pro.app.config.settings import APP_PATHS
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.services.report_service import ReportService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader


class AccountingView(QWidget):
    """Real-time accounting summary with strict Decimal-backed service calculations."""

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
        self.refresh_data()

    def _t(self, text: str) -> str:
        return self.translator.translate_text(text)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_accounting", "Comptabilité"),
            subtitle=self.translator.get(
                "accounting_subtitle",
                self.translator.translate_text("Bilan financier d'exploitation, chiffre d'affaires, charges et résultat net"),
            ),
        )
        layout.addWidget(self.header)

        card = QFrame()
        card.setObjectName("cardContainer")
        content = QVBoxLayout(card)
        content.setContentsMargins(24, 24, 24, 24)
        content.setSpacing(18)

        filters = QHBoxLayout()
        self.from_date = QDateEdit()
        self.from_date.setCalendarPopup(True)
        self.from_date.setDate(QDate.currentDate().addMonths(-1))
        self.to_date = QDateEdit()
        self.to_date.setCalendarPopup(True)
        self.to_date.setDate(QDate.currentDate())
        self.refresh_btn = QPushButton(self.translator.get("accounting_refresh", "Actualiser"))
        self.refresh_btn.clicked.connect(self.refresh_data)
        filters.addWidget(QLabel(self.translator.get("accounting_from", "Du :")))
        filters.addWidget(self.from_date)
        filters.addWidget(QLabel(self.translator.get("accounting_to", "Au :")))
        filters.addWidget(self.to_date)
        filters.addWidget(self.refresh_btn)
        filters.addStretch()
        content.addLayout(filters)

        grid = QGridLayout()
        grid.setSpacing(14)
        self.metric_labels = {}
        metrics = [
            ("invoiced", "accounting_billed", "Total facturé (TTC)"),
            ("collected", "accounting_collected", "Encaissements réels (TTC)"),
            ("receivables", "accounting_receivables", "Créances clients à recouvrer"),
            ("expenses", "accounting_expenses", "Charges d'exploitation (hors salaires)"),
            ("salaries", "accounting_salaries", "Salaires payés"),
            ("profit", "accounting_profit", "Résultat net d'exploitation"),
            ("tax", "accounting_tax_invoiced", "TVA facturée"),
        ]
        for index, (key, translation_key, fallback) in enumerate(metrics):
            box = QFrame()
            box.setObjectName("metricCard")
            box_layout = QVBoxLayout(box)
            title = QLabel(self.translator.get(translation_key, fallback))
            value = QLabel("0.00")
            value.setObjectName("metricValue")
            box_layout.addWidget(title)
            box_layout.addWidget(value)
            self.metric_labels[key] = value
            grid.addWidget(box, index // 2, index % 2)
        content.addLayout(grid)

        actions = QHBoxLayout()
        self.pdf_btn = QPushButton(self.translator.get("accounting_save_pdf", "Enregistrer le bilan comptable PDF"))
        self.pdf_btn.clicked.connect(self._export_pdf)
        actions.addWidget(self.pdf_btn)
        actions.addStretch()
        content.addLayout(actions)

        content.addStretch()
        layout.addWidget(card)

    def refresh_data(self):
        try:
            start = self.from_date.date().toPython()
            end = self.to_date.date().toPython()
            if start > end:
                QMessageBox.warning(self, self._t("Validation"), self._t("La date de début doit être antérieure ou égale à la date de fin."))
                return
            summary = self.report_service.get_financial_summary(start, end)
            currency = self.settings_service.get_currency_symbol()
            values = {
                "invoiced": summary.total_invoiced_revenue,
                "collected": summary.total_collected_payments,
                "receivables": summary.total_outstanding_receivables,
                "expenses": summary.total_expenses,
                "salaries": summary.total_salaries_paid,
                "profit": summary.net_profit,
                "tax": summary.total_tax_invoiced,
            }
            for key, value in values.items():
                self.metric_labels[key].setText(f"{value:,.2f} {currency}")
        except Exception as err:
            QMessageBox.critical(self, self._t("Erreur"), str(err))

    def _export_pdf(self):
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            self._t("Enregistrer Bilan Financier PDF"),
            os.path.join(str(APP_PATHS.exports_dir), "bilan_financier.pdf"),
            "PDF Files (*.pdf)",
        )
        if not out_path:
            return
        try:
            self.report_service.export_financial_statement_pdf(out_path)
            QMessageBox.information(self, self._t("Succès"), f"{self._t('Bilan généré')}:\n{out_path}")
        except Exception as err:
            QMessageBox.critical(self, self._t("Erreur"), str(err))
