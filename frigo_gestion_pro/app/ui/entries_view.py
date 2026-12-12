"""
Bon d'Entrée (Deposit Shipments) Management View
"""
import os
from datetime import date
from typing import Optional
from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.config.settings import APP_PATHS
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.shipment import ShipmentType
from frigo_gestion_pro.app.models.storage import PricingUnit
from frigo_gestion_pro.app.reports.pdf_generator import PDFReportGenerator
from frigo_gestion_pro.app.services.chamber_service import ChamberService
from frigo_gestion_pro.app.services.customer_service import CustomerService
from frigo_gestion_pro.app.services.product_service import ProductService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.services.storage_service import StorageService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_weight, currency_label


from frigo_gestion_pro.app.ui.screen_fit import fit_to_screen


class EntryShipmentDialog(QDialog):
    """Wizard for registering a new commercial deposit (Bon d'Entrée)."""

    def __init__(
        self,
        customer_service: CustomerService,
        product_service: ProductService,
        chamber_service: ChamberService,
        settings_service: SettingsService,
        parent=None,
    ):
        super().__init__(parent)
        self.translator = get_translator()
        self.customer_service = customer_service
        self.product_service = product_service
        self.chamber_service = chamber_service
        self.settings_service = settings_service

        self.setWindowTitle(self.translator.translate_text("Nouveau Bon d'Entrée / وصل دخول جديد"))
        # Wide, readable layout for the seven-column entry grid.
        fit_to_screen(self, 1180, 720, 1050, 650)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Header Info Row
        info_frame = QFrame()
        info_frame.setObjectName("cardContainer")
        i_layout = QHBoxLayout(info_frame)
        i_layout.setSpacing(12)

        # Customer Selector
        c_box = QVBoxLayout()
        c_box.addWidget(QLabel(self.translator.translate_text("Client Déposant *:")))
        self.cb_customer = QComboBox()
        for c in self.customer_service.get_all_customers():
            self.cb_customer.addItem(f"{c.name} ({c.phone or 'Sans tél'})", c.id)
        c_box.addWidget(self.cb_customer)
        i_layout.addLayout(c_box)

        # Date
        d_box = QVBoxLayout()
        d_box.addWidget(QLabel(self.translator.translate_text("Date d'Entrée:")))
        self.dt_entry = QDateEdit()
        self.dt_entry.setCalendarPopup(True)
        self.dt_entry.setDate(QDate.currentDate())
        d_box.addWidget(self.dt_entry)
        i_layout.addLayout(d_box)

        # Driver & Vehicle
        v_box = QVBoxLayout()
        v_box.addWidget(QLabel(self.translator.translate_text("Chauffeur / Véhicule:")))
        self.txt_vehicle = QLineEdit()
        self.txt_vehicle.setPlaceholderText(self.translator.translate_text("Nom chauffeur - Matricule"))
        v_box.addWidget(self.txt_vehicle)
        i_layout.addLayout(v_box)

        layout.addWidget(info_frame)

        # Items Table
        items_lbl_layout = QHBoxLayout()
        items_lbl_layout.addWidget(QLabel(self.translator.translate_text("<b>Marchandises Déposées:</b>")))
        items_lbl_layout.addStretch()

        btn_add_row = QPushButton(self.translator.translate_text("+ Ajouter Ligne Produit"))
        btn_add_row.setObjectName("btnSecondary")
        btn_add_row.clicked.connect(self._add_item_row)
        items_lbl_layout.addWidget(btn_add_row)
        layout.addLayout(items_lbl_layout)

        self.tbl_items = QTableWidget()
        self.tbl_items.setColumnCount(9)
        self.tbl_items.setMinimumHeight(210)
        self.tbl_items.verticalHeader().setDefaultSectionSize(44)
        self.tbl_items.setStyleSheet(
            "QTableWidget { font-size: 11pt; } "
            "QHeaderView::section { font-size: 11pt; font-weight: 700; padding: 8px 6px; } "
            "QComboBox, QDoubleSpinBox, QSpinBox { font-size: 11pt; min-height: 34px; padding: 3px 8px; } "
            "QPushButton { font-size: 11pt; min-height: 34px; padding: 4px 10px; }"
        )
        self.tbl_items.setHorizontalHeaderLabels([
            self.translator.translate_text("Produit"),
            self.translator.translate_text("Chambre Froide"),
            self.translator.translate_text("Poids Brut (kg) *"),
            "Nombre Caisses",
            "Nombre Palettes",
            "Freinte (%)",
            f"Tarif ({currency_label()})",
            self.translator.translate_text("Unité de Tarification"),
            self.translator.translate_text("Actions"),
        ])
        header = self.tbl_items.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        for col, width in {0: 150, 1: 170, 2: 135, 3: 120, 4: 120, 5: 110, 6: 130, 7: 155, 8: 90}.items():
            self.tbl_items.setColumnWidth(col, width)

        self.tbl_items.horizontalHeader().setSectionResizeMode(8, QHeaderView.ResizeToContents)
        layout.addWidget(self.tbl_items)

        # Prepopulate with 1 row
        self._add_item_row()

        # Notes
        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText(self.translator.translate_text("Notes / Remarques sur le déchargement..."))
        layout.addWidget(self.txt_notes)

        # Buttons
        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Valider le Bon d'Entrée"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate_and_submit)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

    def _add_item_row(self):
        row = self.tbl_items.rowCount()
        self.tbl_items.insertRow(row)

        # Products
        cb_prod = QComboBox()
        products = self.product_service.get_all_products(active_only=True)
        for p in products:
            cb_prod.addItem(p.name, p.id)
        self.tbl_items.setCellWidget(row, 0, cb_prod)

        # Chambers
        cb_chamb = QComboBox()
        chambers = self.chamber_service.get_all_chambers()
        for ch in chambers:
            cb_chamb.addItem(f"{ch.code} ({ch.name})", ch.id)
        self.tbl_items.setCellWidget(row, 1, cb_chamb)

        # Weight
        sp_weight = QDoubleSpinBox()
        sp_weight.setRange(0.1, 1000000.0)
        sp_weight.setDecimals(2)
        sp_weight.setValue(1000.0)
        self.tbl_items.setCellWidget(row, 2, sp_weight)

        # Boxes
        sp_boxes = QSpinBox()
        sp_boxes.setRange(0, 100000)
        sp_boxes.setValue(50)
        self.tbl_items.setCellWidget(row, 3, sp_boxes)

        # Pallets
        sp_pallets = QSpinBox()
        sp_pallets.setRange(0, 100000)
        sp_pallets.setValue(0)
        self.tbl_items.setCellWidget(row, 4, sp_pallets)

        # Freinte
        def_freinte = self.settings_service.get_default_freinte_rate()
        sp_freinte = QDoubleSpinBox()
        sp_freinte.setRange(0.0, 50.0)
        sp_freinte.setDecimals(2)
        sp_freinte.setValue(def_freinte)
        self.tbl_items.setCellWidget(row, 5, sp_freinte)

        # Unit price
        sp_price = QDoubleSpinBox()
        sp_price.setRange(0.0, 10000.0)
        sp_price.setDecimals(2)
        sp_price.setValue(0.50)
        self.tbl_items.setCellWidget(row, 6, sp_price)

        # Pricing unit
        cb_unit = QComboBox()
        for unit in PricingUnit:
            cb_unit.addItem(unit.value, unit.value)
        cb_unit.setCurrentIndex(cb_unit.findData(PricingUnit.PER_KG_DAY.value))
        self.tbl_items.setCellWidget(row, 7, cb_unit)

        # Delete row button
        btn_del = QPushButton(self.translator.translate_text("X"))
        btn_del.setObjectName("btnDanger")
        btn_del.clicked.connect(lambda _, r=row: self.tbl_items.removeRow(self.tbl_items.currentRow()))
        self.tbl_items.setCellWidget(row, 8, btn_del)

    def _validate_and_submit(self):
        if self.cb_customer.currentData() is None:
            QMessageBox.warning(self, "Validation", "Veuillez sélectionner un client.")
            return

        if self.tbl_items.rowCount() == 0:
            QMessageBox.warning(self, "Validation", "Veuillez ajouter au moins un produit.")
            return

        self.accept()

    def get_data(self):
        items = []
        for r in range(self.tbl_items.rowCount()):
            cb_p = self.tbl_items.cellWidget(r, 0)
            cb_c = self.tbl_items.cellWidget(r, 1)
            sp_w = self.tbl_items.cellWidget(r, 2)
            sp_bx = self.tbl_items.cellWidget(r, 3)
            sp_pal = self.tbl_items.cellWidget(r, 4)
            sp_f = self.tbl_items.cellWidget(r, 5)
            sp_pr = self.tbl_items.cellWidget(r, 6)
            cb_unit = self.tbl_items.cellWidget(r, 7)

            items.append({
                "product_id": cb_p.currentData(),
                "chamber_id": cb_c.currentData(),
                "weight_kg": sp_w.value(),
                "box_count": sp_bx.value(),
                "pallet_count": sp_pal.value(),
                "freinte_percentage": sp_f.value(),
                "unit_price": sp_pr.value(),
                "pricing_unit": cb_unit.currentData(),
            })

        q_date = self.dt_entry.date()
        entry_d = date(q_date.year(), q_date.month(), q_date.day())

        return {
            "customer_id": self.cb_customer.currentData(),
            "shipment_date": entry_d,
            "vehicle_plate": self.txt_vehicle.text().strip(),
            "notes": self.txt_notes.text().strip(),
            "items": items,
        }


class EntriesView(QWidget):
    """Bon d'Entrée Management View."""

    def __init__(
        self,
        storage_service: StorageService,
        customer_service: CustomerService,
        product_service: ProductService,
        chamber_service: ChamberService,
        settings_service: SettingsService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.storage_service = storage_service
        self.customer_service = customer_service
        self.product_service = product_service
        self.chamber_service = chamber_service
        self.settings_service = settings_service
        self.translator = get_translator()
        self.pdf_gen = PDFReportGenerator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_entries"),
            subtitle="Réception des marchandises, attribution des lots et émission des Bons d'Entrée",
            buttons=[
                ("Actualiser", "secondary", self.refresh_data),
                ("+ Nouveau Bon d'Entrée / وصل دخول جديد", "success", self._open_add_dialog),
            ],
        )
        layout.addWidget(self.header)

        card = QFrame()
        card.setObjectName("cardContainer")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(20, 16, 20, 16)
        c_layout.setSpacing(12)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            self.translator.translate_text("N° Bon d'Entrée"),
            self.translator.translate_text("Date"),
            self.translator.translate_text("Client / Déposant"),
            self.translator.translate_text("Poids Total (kg)"),
            self.translator.translate_text("Total Caisses"),
            "Matricule / Chauffeur",
            self.translator.translate_text("Actions"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        shipments = self.storage_service.get_all_shipments(shipment_type=ShipmentType.ENTRY.value)
        self.table.setRowCount(len(shipments))

        for row, s in enumerate(shipments):
            self.table.setItem(row, 0, QTableWidgetItem(s.shipment_number))
            self.table.setItem(row, 1, QTableWidgetItem(str(s.shipment_date)))
            self.table.setItem(row, 2, QTableWidgetItem(s.customer.name))
            self.table.setItem(row, 3, QTableWidgetItem(format_weight(s.total_weight_kg)))
            self.table.setItem(row, 4, QTableWidgetItem(str(s.total_box_count)))
            self.table.setItem(row, 5, QTableWidgetItem(s.vehicle_plate or "-"))

            btn_pdf = QPushButton(self.translator.translate_text("Imprimer PDF"))
            btn_pdf.setObjectName("btnSecondary")
            btn_pdf.clicked.connect(lambda _, sn=s.shipment_number: self._print_pdf(sn))
            self.table.setCellWidget(row, 6, btn_pdf)

    def _open_add_dialog(self):
        dlg = EntryShipmentDialog(
            customer_service=self.customer_service,
            product_service=self.product_service,
            chamber_service=self.chamber_service,
            settings_service=self.settings_service,
            parent=self,
        )
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                shipment = self.storage_service.create_entry_shipment(
                    customer_id=data["customer_id"],
                    items_data=data["items"],
                    shipment_date=data["shipment_date"],
                    vehicle_plate=data["vehicle_plate"],
                    notes=data["notes"],
                )
                self.refresh_data()
                # Offer to print PDF
                reply = QMessageBox.question(
                    self,
                    self.translator.translate_text("Succès"),
                    f"Bon d'Entrée {shipment.shipment_number} enregistré avec succès !\nSouhaitez-vous imprimer / exporter le PDF ?",
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply == QMessageBox.Yes:
                    self._print_pdf(shipment.shipment_number)
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _print_pdf(self, shipment_number: str):
        shipment = self.storage_service.get_shipment_by_number(shipment_number)
        if not shipment:
            return

        out_path, _ = QFileDialog.getSaveFileName(
            self,
            self.translator.translate_text("Enregistrer Bon d'Entrée PDF"),
            os.path.join(str(APP_PATHS.exports_dir), f"{shipment_number}.pdf"),
            "PDF Files (*.pdf)",
        )
        if out_path:
            company_info = self.settings_service.get_company_profile()
            self.pdf_gen.generate_bon_reception(shipment, out_path, company_info)
            QMessageBox.information(self, "Succès", f"Bon d'Entrée généré:\n{out_path}")
