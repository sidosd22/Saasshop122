"""
Products & Agricultural Goods Directory View
"""
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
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
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.product import PricingUnit, Product
from frigo_gestion_pro.app.services.product_service import ProductService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.utils.helpers import format_currency, currency_label


class ProductDialog(QDialog):
    """Dialog for creating and editing products and standard tariffs."""

    def __init__(self, product: Optional[Product] = None, settings_service=None, parent=None):
        super().__init__(parent)
        self.product = product
        self.settings_service = settings_service
        self.translator = get_translator()
        self.setWindowTitle(self.translator.translate_text("Fiche Produit / بيانات السلعة"))
        self.setFixedSize(420, 360)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(8)

        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText(self.translator.translate_text("ex: Pommes Golden, Dattes Deglet Nour, Viande Congelée"))
        form.addRow(self.translator.translate_text("Désignation Produit *:"), self.txt_name)

        self.cb_category = QComboBox()
        self.cb_category.setEditable(True)
        self.cb_category.addItems(["FRUITS", "LÉGUMES", "DATTES", "VIANDES & VOLAILLES", "POISSONS", "PRODUITS LAITIERS", "GÉNÉRAL"])
        form.addRow(self.translator.translate_text("Catégorie:"), self.cb_category)

        self.spin_freinte = QDoubleSpinBox()
        self.spin_freinte.setRange(0.0, 50.0)
        self.spin_freinte.setDecimals(2)
        self.spin_freinte.setSuffix(" %")
        self.spin_freinte.setValue(2.0)
        form.addRow(self.translator.translate_text("Taux de Freinte par Défaut:"), self.spin_freinte)

        self.spin_price = QDoubleSpinBox()
        self.spin_price.setRange(0.0, 100000.0)
        self.spin_price.setDecimals(2)
        self.spin_price.setSuffix(f" {currency_label()}")
        self.spin_price.setValue(0.50)
        form.addRow(self.translator.translate_text("Tarif Unitaire par Défaut:"), self.spin_price)

        self.cb_unit = QComboBox()
        self.cb_unit.addItem(self.translator.translate_text("Par Kg / Jour (PER_KG_DAY)"), "PER_KG_DAY")
        self.cb_unit.addItem(self.translator.translate_text("Par Caisse / Jour (PER_BOX_DAY)"), "PER_BOX_DAY")
        self.cb_unit.addItem(self.translator.translate_text("Par Kg / Mois (PER_KG_MONTH)"), "PER_KG_MONTH")
        self.cb_unit.addItem(self.translator.translate_text("Par Caisse / Mois (PER_BOX_MONTH)"), "PER_BOX_MONTH")
        self.cb_unit.addItem(self.translator.translate_text("Forfait Fixe par Kg (FLAT_KG)"), "FLAT_KG")
        self.cb_unit.addItem(self.translator.translate_text("Forfait Fixe par Caisse (FLAT_BOX)"), "FLAT_BOX")
        form.addRow(self.translator.translate_text("Unité de Tarification:"), self.cb_unit)

        self.spin_temp = QDoubleSpinBox()
        self.spin_temp.setRange(-30.0, 30.0)
        self.spin_temp.setDecimals(1)
        self.spin_temp.setSuffix(" °C")
        self.spin_temp.setValue(2.0)
        form.addRow(self.translator.translate_text("Température Idéale:"), self.spin_temp)

        layout.addLayout(form)

        if product:
            self.txt_name.setText(product.name)
            self.cb_category.setCurrentText(product.category)
            self.spin_freinte.setValue(float(product.default_freinte_percentage))
            self.spin_price.setValue(float(product.default_unit_price))
            idx = self.cb_unit.findData(product.default_pricing_unit)
            if idx >= 0:
                self.cb_unit.setCurrentIndex(idx)
            self.spin_temp.setValue(float(product.ideal_temp_c))

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_cancel = QPushButton(self.translator.translate_text("Annuler"))
        btn_cancel.setObjectName("btnSecondary")
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton(self.translator.translate_text("Enregistrer"))
        btn_save.setObjectName("btnSuccess")
        btn_save.clicked.connect(self._validate)

        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)

    def _validate(self):
        if not self.txt_name.text().strip():
            QMessageBox.warning(self, self.translator.translate_text("Validation"), self.translator.translate_text("La désignation du produit est obligatoire."))
            return
        self.accept()

    def get_data(self):
        return {
            "name": self.txt_name.text().strip(),
            "category": self.cb_category.currentText().strip().upper(),
            "freinte_pct": self.spin_freinte.value(),
            "unit_price": self.spin_price.value(),
            "pricing_unit": self.cb_unit.currentData() or "PER_KG_DAY",
            "ideal_temp": self.spin_temp.value(),
        }


class ProductsView(QWidget):
    """Products Catalog Management View."""

    def __init__(self, product_service: ProductService, settings_service=None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.product_service = product_service
        self.settings_service = settings_service
        self.translator = get_translator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = PageHeader(
            title=self.translator.get("menu_products"),
            subtitle=self.translator.translate_text("Catalogue des denrées et produits frigorifiés, barème des prix et taux de freinte"),
            buttons=[
                (self.translator.translate_text("Actualiser"), "secondary", self.refresh_data),
                (self.translator.translate_text("+ Nouveau Produit / سلعة جديدة"), "success", self._open_add_dialog),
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
            self.translator.translate_text("ID"),
            self.translator.translate_text("Désignation"),
            self.translator.translate_text("Catégorie"),
            self.translator.translate_text("Freinte Défaut"),
            self.translator.translate_text("Tarif Standard"),
            self.translator.translate_text("Unité Facturation"),
            self.translator.translate_text("Actions"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        c_layout.addWidget(self.table)

        layout.addWidget(card)

    def refresh_data(self):
        products = self.product_service.get_all_products()
        self.table.setRowCount(len(products))

        for row, p in enumerate(products):
            self.table.setItem(row, 0, QTableWidgetItem(str(p.id)))
            self.table.setItem(row, 1, QTableWidgetItem(p.name))
            self.table.setItem(row, 2, QTableWidgetItem(p.category))
            self.table.setItem(row, 3, QTableWidgetItem(f"{p.default_freinte_percentage:.2f} %"))
            self.table.setItem(row, 4, QTableWidgetItem(format_currency(p.default_unit_price)))
            self.table.setItem(row, 5, QTableWidgetItem(p.default_pricing_unit))

            act_w = QWidget()
            act_l = QHBoxLayout(act_w)
            act_l.setContentsMargins(4, 2, 4, 2)
            act_l.setSpacing(4)

            btn_edit = QPushButton(self.translator.translate_text("Modifier"))
            btn_edit.setObjectName("btnSecondary")
            btn_edit.clicked.connect(lambda _, p_id=p.id: self._open_edit_dialog(p_id))

            btn_del = QPushButton(self.translator.translate_text("Supprimer"))
            btn_del.setObjectName("btnDanger")
            btn_del.clicked.connect(lambda _, p_id=p.id: self._delete_product(p_id))

            act_l.addWidget(btn_edit)
            act_l.addWidget(btn_del)
            self.table.setCellWidget(row, 6, act_w)

    def _open_add_dialog(self):
        dlg = ProductDialog(settings_service=self.settings_service, parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.product_service.create_product(
                    name=data["name"],
                    category=data["category"],
                    default_freinte_percentage=data["freinte_pct"],
                    default_unit_price=data["unit_price"],
                    default_pricing_unit=data["pricing_unit"],
                    ideal_temp_c=data["ideal_temp"],
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, self.translator.translate_text("Erreur"), str(err))

    def _open_edit_dialog(self, product_id: int):
        product = self.product_service.get_product_by_id(product_id)
        if not product:
            return
        dlg = ProductDialog(product=product, settings_service=self.settings_service, parent=self)
        if dlg.exec() == QDialog.Accepted:
            data = dlg.get_data()
            try:
                self.product_service.update_product(
                    product_id=product_id,
                    name=data["name"],
                    category=data["category"],
                    default_freinte_percentage=data["freinte_pct"],
                    default_unit_price=data["unit_price"],
                    default_pricing_unit=data["pricing_unit"],
                    ideal_temp_c=data["ideal_temp"],
                    humidity_percentage=float(product.humidity_percentage),
                )
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, self.translator.translate_text("Erreur"), str(err))

    def _delete_product(self, product_id: int):
        reply = QMessageBox.question(
            self, self.translator.translate_text("Confirmation"), self.translator.translate_text("Supprimer ou désactiver ce produit ?"), QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                self.product_service.delete_product(product_id)
                self.refresh_data()
            except Exception as err:
                QMessageBox.critical(self, self.translator.translate_text("Erreur"), str(err))
