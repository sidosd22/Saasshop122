"""
Bon de Sortie (Withdrawals & Stock Exits) Management View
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
from frigo_gestion_pro.app.business.freinte import FreinteCalculator
from frigo_gestion_pro.app.business.pricing import PricingCalculator
from frigo_gestion_pro.app.config.settings import APP_PATHS
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.shipment import ShipmentType
from frigo_gestion_pro.app.reports.pdf_generator import PDFReportGenerator
from frigo_gestion_pro.app.services.customer_service import CustomerService
from frigo_gestion_pro.app.services.invoice_service import InvoiceService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.services.storage_service import StorageService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_currency, currency_label, format_weight


from frigo_gestion_pro.app.ui.screen_fit import fit_to_screen


class ExitShipmentDialog(QDialog):
    """Wizard for stock withdrawal, automated freinte calculation, and storage fee valuation."""

    def __init__(
        self,
        customer_service: CustomerService,
        storage_service: StorageService,
        settings_service: SettingsService,
        parent=None,
    ):
        super().__init__(parent)
        self.translator = get_translator()
        self.customer_service = customer_service
        self.storage_service = storage_service
        self.settings_service = settings_service

        self.setWindowTitle(self.translator.translate_text("Nouveau Bon de Sortie / وصل خروج جديد"))
        fit_to_screen(self, 1250, 720, 1100, 680)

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
        self.cb_customer.currentIndexChanged.connect(self._on_customer_changed)
        for c in self.customer_service.get_all_customers():
            self.cb_customer.addItem(f"{c.name}", c.id)
        c_box.addWidget(self.cb_customer)
        i_layout.addLayout(c_box)

        # Exit Date
        d_box = QVBoxLayout()
        d_box.addWidget(QLabel(self.translator.translate_text("Date de Sortie:")))
        self.dt_exit = QDateEdit()
        self.dt_exit.setCalendarPopup(True)
        self.dt_exit.setDate(QDate.currentDate())
        self.dt_exit.dateChanged.connect(self._recalculate_all)
        d_box.addWidget(self.dt_exit)
        i_layout.addLayout(d_box)

        # Driver & Vehicle
        v_box = QVBoxLayout()
        v_box.addWidget(QLabel(self.translator.translate_text("Chauffeur / Véhicule:")))
        self.txt_vehicle = QLineEdit()
        self.txt_vehicle.setPlaceholderText(self.translator.translate_text("Nom chauffeur - Matricule"))
        v_box.addWidget(self.txt_vehicle)
        i_layout.addLayout(v_box)

        layout.addWidget(info_frame)

        # Active Batches Selection
        layout.addWidget(QLabel(self.translator.translate_text("<b>Lots en Stock à Décharger (Cochez les lots à sortir):</b>")))

        self.tbl_batches = QTableWidget()
        self.tbl_batches.setColumnCount(10)
        self.tbl_batches.setHorizontalHeaderLabels([
            self.translator.translate_text("Sélection"),
            self.translator.translate_text("N° Lot"),
            self.translator.translate_text("Produit"),
            self.translator.translate_text("Chambre"),
            self.translator.translate_text("Date Entrée"),
            "Stock Dispo (kg)",
            self.translator.translate_text("Sortie Poids (kg) *"),
            self.translator.translate_text("Sortie Caisses"),
            self.translator.translate_text("Sortie Palettes"),
            self.translator.translate_text("Frais Estimés"),
        ])
        header = self.tbl_batches.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setMinimumHeight(42)
        header.setDefaultAlignment(Qt.AlignCenter)
        self.tbl_batches.setMinimumHeight(260)
        self.tbl_batches.verticalHeader().setDefaultSectionSize(44)
        self.tbl_batches.setStyleSheet("QTableWidget { font-size: 11pt; } QHeaderView::section { font-size: 11pt; font-weight: 700; padding: 8px 6px; }")
        for col, width in enumerate([105, 140, 135, 105, 125, 175, 145, 120, 120, 145]):
            self.tbl_batches.setColumnWidth(col, width)
        layout.addWidget(self.tbl_batches)

        # Summary Frame
        sum_frame = QFrame()
        sum_frame.setObjectName("cardContainer")
        s_layout = QHBoxLayout(sum_frame)
        self.lbl_sum_weight = QLabel(self.translator.translate_text("Poids Brut: 0 kg"))
        self.lbl_sum_freinte = QLabel(self.translator.translate_text("Freinte: 0 kg"))
        self.lbl_sum_net = QLabel(self.translator.translate_text("Poids Net: 0 kg"))
        self.lbl_sum_fee = QLabel(f"Total Prestations: 0.00 {currency_label()}")
        for label in (self.lbl_sum_weight, self.lbl_sum_freinte, self.lbl_sum_net):
            label.setStyleSheet("font-size: 12pt; font-weight: 600; color: #EAF6FF;")
        self.lbl_sum_fee.setStyleSheet("font-weight: 700; color: #62E0D0; font-size: 14pt;")

        s_layout.addWidget(self.lbl_sum_weight)
        s_layout.addWidget(self.lbl_sum_freinte)
        s_layout.addWidget(self.lbl_sum_net)
        s_layout.addStretch()
        s_layout.addWidget(self.lbl_sum_fee)
        layout.addWidget(sum_frame)

        # Notes
        self.txt_notes = QLineEdit()
        self.txt_notes.setPlaceholderText(self.translator.translate_text("Notes / Remarques..."))
        layout.addWidget(self.txt_notes)

        # Buttons
        b_layout = QHBoxLayout()
        b_layout.addStretch()

        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Valider le Bon de Sortie"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate_and_submit)

        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_save)
        layout.addLayout(b_layout)

        # Populate customer batches
        self._on_customer_changed()

    def _on_customer_changed(self):
        cust_id = self.cb_customer.currentData()
        if not cust_id:
            self.tbl_batches.setRowCount(0)
            return

        active_batches = [
            b for b in self.storage_service.get_active_batches()
            if b.customer_id == cust_id
        ]

        self.tbl_batches.setRowCount(len(active_batches))
        for row, b in enumerate(active_batches):
            # 0: Checkbox
            chk = QPushButton(self.translator.translate_text("Sortir"))
            chk.setObjectName("btnSecondary")
            chk.setCheckable(True)
            chk.setMinimumWidth(105)
            chk.setMinimumHeight(34)
            chk.toggled.connect(self._recalculate_all)
            self.tbl_batches.setCellWidget(row, 0, chk)

            # 1: Lot number (store batch object in UserRole)
            item_lot = QTableWidgetItem(b.batch_number)
            item_lot.setData(Qt.UserRole, b)
            self.tbl_batches.setItem(row, 1, item_lot)

            self.tbl_batches.setItem(row, 2, QTableWidgetItem(b.product.name))
            self.tbl_batches.setItem(row, 3, QTableWidgetItem(b.chamber.code))
            self.tbl_batches.setItem(row, 4, QTableWidgetItem(str(b.entry_date)))
            self.tbl_batches.setItem(row, 5, QTableWidgetItem(f"{float(b.remaining_weight_kg):,.1f} kg ({b.remaining_box_count} c.)"))

            # 6: Exit weight spinbox
            sp_wt = QDoubleSpinBox()
            sp_wt.setRange(0.0, float(b.remaining_weight_kg))
            sp_wt.setDecimals(2)
            sp_wt.setValue(float(b.remaining_weight_kg))
            sp_wt.valueChanged.connect(self._recalculate_all)
            self.tbl_batches.setCellWidget(row, 6, sp_wt)

            # 7: Exit boxes spinbox
            sp_bx = QSpinBox()
            sp_bx.setRange(0, b.remaining_box_count)
            sp_bx.setValue(b.remaining_box_count)
            sp_bx.valueChanged.connect(self._recalculate_all)
            self.tbl_batches.setCellWidget(row, 7, sp_bx)

            # 8: Exit pallets
            sp_pal = QSpinBox()
            sp_pal.setRange(0, b.remaining_pallet_count)
            sp_pal.setValue(b.remaining_pallet_count)
            sp_pal.valueChanged.connect(self._recalculate_all)
            self.tbl_batches.setCellWidget(row, 8, sp_pal)

            # 9: Estimated fee
            self.tbl_batches.setItem(row, 9, QTableWidgetItem(f"0.00 {currency_label()}"))

        self._recalculate_all()

    def _recalculate_all(self):
        tot_wt = 0.0
        tot_fr = 0.0
        tot_net = 0.0
        tot_fee = 0.0

        q_date = self.dt_exit.date()
        exit_d = date(q_date.year(), q_date.month(), q_date.day())

        for r in range(self.tbl_batches.rowCount()):
            btn_chk = self.tbl_batches.cellWidget(r, 0)
            if not btn_chk or not btn_chk.isChecked():
                if btn_chk:
                    btn_chk.setText(self.translator.get("Sortir"))
                self.tbl_batches.setItem(r, 9, QTableWidgetItem(f"0.00 {currency_label()}"))
                continue

            btn_chk.setText(self.translator.get("✓ Sélectionné"))
            batch_item = self.tbl_batches.item(r, 1)
            batch = batch_item.data(Qt.UserRole)
            sp_wt = self.tbl_batches.cellWidget(r, 6)
            sp_bx = self.tbl_batches.cellWidget(r, 7)
            sp_pal = self.tbl_batches.cellWidget(r, 8)

            exit_w = sp_wt.value()
            exit_b = sp_bx.value()
            exit_pal = sp_pal.value()

            fr_kg, net_kg = FreinteCalculator.compute_net_and_freinte(exit_w, batch.freinte_percentage)
            fee = PricingCalculator.calculate_storage_fee(
                pricing_unit=batch.pricing_unit,
                unit_price=batch.unit_price,
                weight_kg=net_kg,
                box_count=exit_b,
                pallet_count=exit_pal,
                entry_date=batch.entry_date,
                exit_date=exit_d,
            )

            tot_wt += exit_w
            tot_fr += float(fr_kg)
            tot_net += float(net_kg)
            tot_fee += float(fee)

            self.tbl_batches.setItem(r, 9, QTableWidgetItem(format_currency(fee)))

        self.lbl_sum_weight.setText(f"Poids Brut: {tot_wt:,.1f} kg")
        self.lbl_sum_freinte.setText(f"Freinte: {tot_fr:,.1f} kg")
        self.lbl_sum_net.setText(f"Poids Net: {tot_net:,.1f} kg")
        self.lbl_sum_fee.setText(f"Total Prestations: {format_currency(tot_fee)}")

    def _validate_and_submit(self):
        items = self.get_data()["items"]
        if not items:
            QMessageBox.warning(self, "Validation", "Veuillez sélectionner au moins un lot à sortir.")
            return
        self.accept()

    def get_data(self):
        items = []
        for r in range(self.tbl_batches.rowCount()):
            btn_chk = self.tbl_batches.cellWidget(r, 0)
            if btn_chk and btn_chk.isChecked():
                batch = self.tbl_batches.item(r, 1).data(Qt.UserRole)
                sp_wt = self.tbl_batches.cellWidget(r, 6)
                sp_bx = self.tbl_batches.cellWidget(r, 7)
                sp_pal = self.tbl_batches.cellWidget(r, 8)
                items.append({
                    "batch_id": batch.id,
                    "weight_kg": sp_wt.value(),
                    "box_count": sp_bx.value(),
                    "pallet_count": sp_pal.value(),
                })

        q_date = self.dt_exit.date()
        exit_d = date(q_date.year(), q_date.month(), q_date.day())

        return {
            "customer_id": self.cb_customer.currentData(),
            "shipment_date": exit_d,
            "vehicle_plate": self.txt_vehicle.text().strip(),
            "notes": self.txt_notes.text().strip(),
            "items": items,
        }


class ExitsView(QWidget):
    """Bon de Sortie Management View."""

    def __init__(
        self,
        storage_service: StorageService,
        customer_service: CustomerService,
        invoice_service: InvoiceService,
        settings_service: SettingsService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.storage_service = storage_service
        self.customer_service = customer_service
        self.invoice_service = invoice_service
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
            title=self.translator.get("menu_exits"),
            subtitle="Déstockage des marchandises, calcul automatique de la freinte et facturation",
            buttons=[
                ("Actualiser", "secondary", self.refresh_data),
                ("+ Nouveau Bon de Sortie / وصل خروج جديد", "success", self._open_add_dialog),
            ],
        )
        layout.addWidget(self.header)

        card = QFrame()
        card.setObjectName("cardContainer")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(20, 16, 20, 16)
        c_layout.setSpacing(12)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            self.translator.translate_text("N° Bon de Sortie"),
            self.translator.translate_text("Date"),
            self.translator.translate_text("Client / Déposant"),
            self.translator.translate_text("Poids Brut (kg)"),
            "Freinte (kg)",
            self.translator.translate_text("Poids Net (kg)"),
            f"Montant ({currency_label()})",
            self.translator.translate_text("Actions"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        shipments = self.storage_service.get_all_shipments(shipment_type=ShipmentType.EXIT.value)
        self.table.setRowCount(len(shipments))

        for row, s in enumerate(shipments):
            self.table.setItem(row, 0, QTableWidgetItem(s.shipment_number))
            self.table.setItem(row, 1, QTableWidgetItem(str(s.shipment_date)))
            self.table.setItem(row, 2, QTableWidgetItem(s.customer.name))
            self.table.setItem(row, 3, QTableWidgetItem(format_weight(s.total_weight_kg)))
            self.table.setItem(row, 4, QTableWidgetItem(format_weight(s.freinte_kg)))
            self.table.setItem(row, 5, QTableWidgetItem(format_weight(s.net_weight_kg)))
            self.table.setItem(row, 6, QTableWidgetItem(format_currency(s.calculated_fee)))

            act_w = QWidget()
            act_l = QHBoxLayout(act_w)
            act_l.setContentsMargins(4, 2, 4, 2)
            act_l.setSpacing(4)

            btn_pdf = QPushButton(self.translator.translate_text("Imprimer PDF"))
            btn_pdf.setObjectName("btnSecondary")
            btn_pdf.clicked.connect(lambda _, sn=s.shipment_number: self._print_pdf(sn))

            btn_inv = QPushButton(self.translator.translate_text("Générer Facture"))
            btn_inv.setObjectName("btnSuccess")
            btn_inv.clicked.connect(lambda _, s_id=s.id: self._create_invoice_for_shipment(s_id))

            act_l.addWidget(btn_pdf)
            act_l.addWidget(btn_inv)
            self.table.setCellWidget(row, 7, act_w)

    def _open_add_dialog(self):
        dlg = ExitShipmentDialog(
            customer_service=self.customer_service,
            storage_service=self.storage_service,
            settings_service=self.settings_service,
            parent=self,
        )
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                shipment = self.storage_service.create_exit_shipment(
                    customer_id=data["customer_id"],
                    exit_items_data=data["items"],
                    shipment_date=data["shipment_date"],
                    vehicle_plate=data["vehicle_plate"],
                    notes=data["notes"],
                )
                self.refresh_data()

                # Prompt for invoice generation
                reply = QMessageBox.question(
                    self,
                    self.translator.translate_text("Sortie Enregistrée"),
                    f"Bon de Sortie {shipment.shipment_number} validé avec succès !\nMontant total calculé : {format_currency(shipment.calculated_fee)}\n\nSouhaitez-vous générer automatiquement la facture commerciale correspondante ?",
                    QMessageBox.Yes | QMessageBox.No,
                )
                if reply == QMessageBox.Yes:
                    self._create_invoice_for_shipment(shipment.id)
                else:
                    self._print_pdf(shipment.shipment_number)
            except Exception as err:
                QMessageBox.critical(self, "Erreur", str(err))

    def _create_invoice_for_shipment(self, shipment_id: int):
        try:
            inv = self.invoice_service.create_invoice_from_exit_shipment(shipment_id)
            QMessageBox.information(
                self,
                self.translator.translate_text("Facture Générée"),
                f"Facture #{inv.invoice_number} ({format_currency(inv.total_amount)} TTC) générée avec succès !",
            )
        except Exception as err:
            QMessageBox.critical(self, "Erreur", str(err))

    def _print_pdf(self, shipment_number: str):
        shipment = self.storage_service.get_shipment_by_number(shipment_number)
        if not shipment:
            return

        out_path, _ = QFileDialog.getSaveFileName(
            self,
            self.translator.translate_text("Enregistrer Bon de Sortie PDF"),
            os.path.join(str(APP_PATHS.exports_dir), f"{shipment_number}.pdf"),
            "PDF Files (*.pdf)",
        )
        if out_path:
            company_info = self.settings_service.get_company_profile()
            self.pdf_gen.generate_bon_sortie(shipment, out_path, company_info)
            QMessageBox.information(self, "Succès", f"Bon de Sortie généré:\n{out_path}")
