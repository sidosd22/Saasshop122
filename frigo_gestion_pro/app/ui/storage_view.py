"""
Active Storage Stock & Lot Inventory View
"""
import os
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.config.settings import APP_PATHS
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.reports.excel_exporter import ExcelExporter
from frigo_gestion_pro.app.services.chamber_service import ChamberService
from frigo_gestion_pro.app.services.customer_service import CustomerService
from frigo_gestion_pro.app.services.storage_service import StorageService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_weight


class StorageView(QWidget):
    """Realtime Inventory of Batches and Pallets stored in Chambers."""

    def __init__(
        self,
        storage_service: StorageService,
        chamber_service: ChamberService,
        customer_service: CustomerService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.storage_service = storage_service
        self.chamber_service = chamber_service
        self.customer_service = customer_service
        self.translator = get_translator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_storage"),
            subtitle="Inventaire des lots en chambre froide, suivi des poids et durées de conservation",
            buttons=[
                ("Exporter Inventaire (Excel)", "secondary", self._export_excel),
                ("Actualiser", "secondary", self.refresh_data),
            ],
        )
        layout.addWidget(self.header)

        card = QFrame()
        card.setObjectName("cardContainer")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(20, 16, 20, 16)
        c_layout.setSpacing(12)

        # Filters
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(10)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText(self.translator.translate_text("Rechercher lot, client ou produit..."))
        self.txt_search.textChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.txt_search)

        self.cb_chamber_filter = QComboBox()
        self.cb_chamber_filter.addItem(self.translator.translate_text("Toutes les Chambres"), None)
        self.cb_chamber_filter.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.cb_chamber_filter)

        c_layout.addLayout(filter_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            self.translator.translate_text("N° Lot"),
            self.translator.translate_text("Déposant / Client"),
            self.translator.translate_text("Produit"),
            self.translator.translate_text("Chambre"),
            self.translator.translate_text("Date Entrée"),
            self.translator.translate_text("Poids Initial"),
            self.translator.translate_text("Poids Restant"),
            "Caisses Restantes",
            self.translator.translate_text("Statut"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        # Reload chamber filter items
        self.cb_chamber_filter.blockSignals(True)
        self.cb_chamber_filter.clear()
        self.cb_chamber_filter.addItem(self.translator.translate_text("Toutes les Chambres"), None)
        for ch in self.chamber_service.get_all_chambers():
            self.cb_chamber_filter.addItem(f"{ch.code} - {ch.name}", ch.id)
        self.cb_chamber_filter.blockSignals(False)

        self._apply_filters()

    def _apply_filters(self):
        query = self.txt_search.text().strip().lower()
        selected_ch_id = self.cb_chamber_filter.currentData()

        batches = self.storage_service.get_active_batches()
        filtered = []
        for b in batches:
            if selected_ch_id and b.chamber_id != selected_ch_id:
                continue
            if query:
                match = (
                    query in b.batch_number.lower()
                    or query in b.customer.name.lower()
                    or query in b.product.name.lower()
                    or query in b.chamber.code.lower()
                )
                if not match:
                    continue
            filtered.append(b)

        self.table.setRowCount(len(filtered))
        for row, b in enumerate(filtered):
            self.table.setItem(row, 0, QTableWidgetItem(b.batch_number))
            self.table.setItem(row, 1, QTableWidgetItem(b.customer.name))
            self.table.setItem(row, 2, QTableWidgetItem(b.product.name))
            self.table.setItem(row, 3, QTableWidgetItem(b.chamber.code))
            self.table.setItem(row, 4, QTableWidgetItem(str(b.entry_date)))
            self.table.setItem(row, 5, QTableWidgetItem(format_weight(b.initial_weight_kg)))
            self.table.setItem(row, 6, QTableWidgetItem(format_weight(b.remaining_weight_kg)))
            self.table.setItem(row, 7, QTableWidgetItem(str(b.remaining_box_count)))
            self.table.setItem(row, 8, QTableWidgetItem(b.status))

    def _export_excel(self):
        batches = self.storage_service.get_active_batches()
        data = []
        for b in batches:
            data.append({
                "N° Lot": b.batch_number,
                "Client": b.customer.name,
                "Produit": b.product.name,
                "Chambre": b.chamber.code,
                "Date Entrée": str(b.entry_date),
                "Poids Initial (kg)": float(b.initial_weight_kg),
                "Poids Restant (kg)": float(b.remaining_weight_kg),
                "Caisses": b.remaining_box_count,
                "Statut": b.status,
            })
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Exporter Lots", os.path.join(str(APP_PATHS.exports_dir), "inventaire_lots.xlsx"), "Excel Files (*.xlsx)"
        )
        if out_path:
            ExcelExporter.export_to_excel(
                data,
                headers=["N° Lot", "Client", "Produit", "Chambre", "Date Entrée", "Poids Initial (kg)", "Poids Restant (kg)", "Caisses", "Statut"],
                output_path=out_path,
                sheet_name="Inventaire Actif",
            )
            QMessageBox.information(self, "Succès", f"Export terminé:\n{out_path}")
