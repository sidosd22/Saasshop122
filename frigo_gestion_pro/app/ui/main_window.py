"""
Main Application Window for Frigo Gestion Pro
"""
from typing import Optional
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.user import User
from frigo_gestion_pro.app.services.auth_service import AuthService
from frigo_gestion_pro.app.services.backup_service import BackupService
from frigo_gestion_pro.app.services.chamber_service import ChamberService
from frigo_gestion_pro.app.services.customer_service import CustomerService
from frigo_gestion_pro.app.services.employee_service import EmployeeService
from frigo_gestion_pro.app.services.expense_service import ExpenseService
from frigo_gestion_pro.app.services.invoice_service import InvoiceService
from frigo_gestion_pro.app.services.license_service import LicenseService
from frigo_gestion_pro.app.services.payment_service import PaymentService
from frigo_gestion_pro.app.services.product_service import ProductService
from frigo_gestion_pro.app.services.report_service import ReportService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.services.storage_service import StorageService
from frigo_gestion_pro.app.services.temperature_service import TemperatureService
from frigo_gestion_pro.app.ui.accounting_view import AccountingView
from frigo_gestion_pro.app.ui.backup_view import BackupView
from frigo_gestion_pro.app.ui.chambers_view import ChambersView
from frigo_gestion_pro.app.ui.customers_view import CustomersView
from frigo_gestion_pro.app.ui.dashboard_view import DashboardView
from frigo_gestion_pro.app.ui.employees_view import EmployeesView
from frigo_gestion_pro.app.ui.entries_view import EntriesView
from frigo_gestion_pro.app.ui.expenses_view import ExpensesView
from frigo_gestion_pro.app.ui.exits_view import ExitsView
from frigo_gestion_pro.app.ui.freinte_test_view import FreinteTestView
from frigo_gestion_pro.app.ui.home_view import HomeView
from frigo_gestion_pro.app.ui.invoices_view import InvoicesView
from frigo_gestion_pro.app.ui.license_view import LicenseView
from frigo_gestion_pro.app.ui.payments_view import PaymentsView
from frigo_gestion_pro.app.ui.products_view import ProductsView
from frigo_gestion_pro.app.ui.reports_view import ReportsView
from frigo_gestion_pro.app.ui.settings_view import SettingsView
from frigo_gestion_pro.app.ui.storage_view import StorageView
from frigo_gestion_pro.app.ui.temperatures_view import TemperaturesView
from frigo_gestion_pro.app.utils.logger import logger
from frigo_gestion_pro.app.utils.assets import asset_path


from frigo_gestion_pro.app.ui.screen_fit import fit_to_screen


class MainWindow(QMainWindow):
    """
    Main Application Window orchestrating sidebar navigation, user sessions,
    and business domain views.
    """

    def __init__(
        self,
        current_user: User,
        db_manager: Optional[DatabaseManager] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.current_user = current_user
        self.db = db_manager or DatabaseManager()
        self.translator = get_translator()

        # Initialize all Domain Services
        self.auth_service = AuthService(self.db)
        self.settings_service = SettingsService(self.db)
        self.customer_service = CustomerService(self.db)
        self.chamber_service = ChamberService(self.db)
        self.product_service = ProductService(self.db)
        self.storage_service = StorageService(self.db)
        self.invoice_service = InvoiceService(self.db)
        self.payment_service = PaymentService(self.db)
        self.expense_service = ExpenseService(self.db)
        self.employee_service = EmployeeService(self.db)
        self.temperature_service = TemperatureService(self.db)
        self.report_service = ReportService(self.db)
        self.backup_service = BackupService(self.db)
        self.license_service = LicenseService(self.db)

        self.setWindowTitle(self.translator.translate_text("Frigo Manager — Cold Storage Management"))
        self.setWindowIcon(QIcon(asset_path("frigo_manager.ico")))
        fit_to_screen(self, 1280, 800, 1024, 680)

        self._setup_ui()
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        self._apply_active_language()

    def _setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        self.main_layout = QHBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # 1. Sidebar Navigation
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(230)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # App Brand
        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("appTitle")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.setMinimumHeight(92)
        logo = QPixmap(asset_path("frigo_manager_logo_dark.png"))
        if not logo.isNull():
            self.lbl_title.setPixmap(logo.scaled(206, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.lbl_sub = QLabel(self.translator.translate_text("Cold Storage Management"))
        self.lbl_sub.setObjectName("appSubtitle")
        self.lbl_sub.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(self.lbl_title)
        sidebar_layout.addWidget(self.lbl_sub)

        # Nav Buttons Scroll Area
        nav_scroll = QScrollArea()
        nav_scroll.setWidgetResizable(True)
        nav_scroll.setFrameShape(QFrame.NoFrame)
        nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        nav_container = QWidget()
        self.nav_layout = QVBoxLayout(nav_container)
        self.nav_layout.setContentsMargins(0, 0, 0, 0)
        self.nav_layout.setSpacing(2)

        self.nav_btn_group = QButtonGroup(self)
        self.nav_btn_group.setExclusive(True)

        self.nav_buttons = {}
        self.views = {}

        # Define Navigation Items
        self.nav_items = [
            ("home", "menu_home", self.translator.translate_text("Accueil & Vue Générale")),
            ("dashboard", "menu_dashboard", self.translator.translate_text("Tableau de Bord")),
            ("customers", "menu_customers", self.translator.translate_text("Clients & Déposants")),
            ("chambers", "menu_chambers", self.translator.translate_text("Chambres Froides")),
            ("products", "menu_products", self.translator.translate_text("Produits & Tarifs")),
            ("storage", "menu_storage", self.translator.translate_text("Stock & Lots Actifs")),
            ("entries", "menu_entries", self.translator.translate_text("Bons d'Entrée")),
            ("exits", "menu_exits", self.translator.translate_text("Bons de Sortie")),
            ("invoices", "menu_invoices", self.translator.translate_text("Factures Commerciales")),
            ("payments", "menu_payments", self.translator.translate_text("Encaissements")),
            ("expenses", "menu_expenses", self.translator.translate_text("Dépenses d'Exploitation")),
            ("accounting", "menu_accounting", self.translator.translate_text("Comptabilité & Bilan")),
            ("employees", "menu_employees", self.translator.translate_text("Gestion du Personnel")),
            ("temperatures", "menu_temperatures", self.translator.translate_text("Suivi Températures")),
            ("reports", "menu_reports", self.translator.translate_text("Rapports & Exports")),
            ("backup", "menu_backup", self.translator.translate_text("Sauvegardes Base")),
            ("settings", "menu_settings", self.translator.translate_text("Configuration")),
            ("license", "menu_license", self.translator.translate_text("Licence Logicielle")),
            ("freinte_test", "menu_freinte_test", self.translator.translate_text("Test Freinte & Poids Net")),
        ]

        for idx, (key, trans_key, default_lbl) in enumerate(self.nav_items):
            btn = QPushButton(default_lbl)
            btn.setCheckable(True)
            btn.setProperty("nav_key", key)
            btn.clicked.connect(lambda _, k=key: self.navigate_to(k))
            self.nav_btn_group.addButton(btn, idx)
            self.nav_layout.addWidget(btn)
            self.nav_buttons[key] = btn

        self.nav_layout.addStretch()
        nav_scroll.setWidget(nav_container)
        sidebar_layout.addWidget(nav_scroll)

        # User Info & Language Bar in Sidebar Footer
        user_footer = QFrame()
        user_footer.setStyleSheet("background-color: #0B1120; border-top: 1px solid #1E293B; padding: 10px;")
        uf_l = QVBoxLayout(user_footer)
        uf_l.setSpacing(6)

        self.lbl_user_name = QLabel(f"👤 {self.current_user.full_name or self.current_user.username}")
        self.lbl_user_name.setStyleSheet("color: #FFFFFF; font-weight: bold; font-size: 12px;")
        self.lbl_user_role = QLabel(f"Rôle: {self.current_user.role}")
        self.lbl_user_role.setStyleSheet("color: #94A3B8; font-size: 11px;")
        uf_l.addWidget(self.lbl_user_name)
        uf_l.addWidget(self.lbl_user_role)

        # Quick Language Toggle
        lang_h = QHBoxLayout()
        btn_fr = QPushButton(self.translator.translate_text("FR"))
        self.btn_fr = btn_fr
        btn_fr.setObjectName("languageButton")
        btn_fr.setFixedSize(46, 30)
        btn_fr.setAutoDefault(False)
        btn_fr.setStyleSheet("QPushButton#languageButton { background-color: #0B2947; color: #FFFFFF; border: 2px solid #45D6E2; border-radius: 6px; padding: 2px; font-size: 11px; font-weight: bold; } QPushButton#languageButton:hover { background-color: #167FC1; color: #FFFFFF; }")
        btn_fr.clicked.connect(lambda: self._switch_language("fr"))

        btn_ar = QPushButton(self.translator.translate_text("عربي"))
        self.btn_ar = btn_ar
        btn_ar.setObjectName("languageButton")
        btn_ar.setFixedSize(52, 30)
        btn_ar.setAutoDefault(False)
        btn_ar.setStyleSheet("QPushButton#languageButton { background-color: #0B2947; color: #FFFFFF; border: 2px solid #45D6E2; border-radius: 6px; padding: 2px; font-size: 11px; font-weight: bold; } QPushButton#languageButton:hover { background-color: #167FC1; color: #FFFFFF; }")
        btn_ar.clicked.connect(lambda: self._switch_language("ar"))

        btn_en = QPushButton(self.translator.translate_text("EN"))
        self.btn_en = btn_en
        btn_en.setObjectName("languageButton")
        btn_en.setFixedSize(46, 30)
        btn_en.setAutoDefault(False)
        btn_en.setStyleSheet("QPushButton#languageButton { background-color: #0B2947; color: #FFFFFF; border: 2px solid #45D6E2; border-radius: 6px; padding: 2px; font-size: 11px; font-weight: bold; } QPushButton#languageButton:hover { background-color: #167FC1; color: #FFFFFF; }")
        btn_en.clicked.connect(lambda: self._switch_language("en"))

        lang_h.addWidget(btn_fr)
        lang_h.addWidget(btn_ar)
        lang_h.addWidget(btn_en)
        lang_h.addStretch()
        uf_l.addLayout(lang_h)

        sidebar_layout.addWidget(user_footer)
        self.main_layout.addWidget(self.sidebar)

        # 2. Main Content Stack
        self.stack = QStackedWidget()
        self._init_views()
        self.main_layout.addWidget(self.stack)

        # 3. Status Bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Frigo Manager prêt. Base SQLite connectée en mode WAL sécurisé.")

        # Default to Home
        self.navigate_to("home")

    def _init_views(self):
        """Lazy instantiates all domain views into stacked widget."""
        home_v = HomeView(
            self.current_user,
            self.settings_service,
            self.license_service,
            self.report_service,
            self.chamber_service,
            self.storage_service,
        )
        home_v.navigate_requested.connect(self.navigate_to)
        self.views["home"] = home_v

        self.views["dashboard"] = DashboardView(self.report_service, self.chamber_service, self.storage_service)
        self.views["customers"] = CustomersView(
            self.customer_service,
            self.settings_service,
            payment_service=self.payment_service,
            invoice_service=self.invoice_service,
        )
        self.views["chambers"] = ChambersView(self.chamber_service)
        self.views["products"] = ProductsView(self.product_service, self.settings_service)
        self.views["storage"] = StorageView(self.storage_service, self.chamber_service, self.customer_service)
        self.views["entries"] = EntriesView(self.storage_service, self.customer_service, self.product_service, self.chamber_service, self.settings_service)
        self.views["exits"] = ExitsView(self.storage_service, self.customer_service, self.invoice_service, self.settings_service)
        self.views["invoices"] = InvoicesView(self.invoice_service, self.customer_service, self.settings_service)
        self.views["payments"] = PaymentsView(self.payment_service, self.customer_service, self.invoice_service, self.settings_service)
        self.views["expenses"] = ExpensesView(self.expense_service)
        self.views["accounting"] = AccountingView(self.report_service, self.settings_service)
        self.views["employees"] = EmployeesView(self.employee_service, self.settings_service)
        self.views["temperatures"] = TemperaturesView(self.temperature_service, self.chamber_service)
        self.views["reports"] = ReportsView(self.report_service, self.settings_service)
        self.views["backup"] = BackupView(self.backup_service)
        self.views["settings"] = SettingsView(self.settings_service, self.auth_service)
        self.views["license"] = LicenseView(self.license_service)
        self.views["freinte_test"] = FreinteTestView()

        for key, view in self.views.items():
            self.stack.addWidget(view)

    def navigate_to(self, view_key: str):
        """Switches visible view and refreshes its dataset."""
        if view_key in self.views:
            view = self.views[view_key]
            self.stack.setCurrentWidget(view)
            btn = self.nav_buttons.get(view_key)
            if btn:
                btn.setChecked(True)

            if hasattr(view, "refresh_data"):
                try:
                    view.refresh_data()
                except Exception as err:
                    logger.warning(f"Error refreshing view {view_key}: {err}")
            elif hasattr(view, "refresh_status"):
                try:
                    view.refresh_status()
                except Exception as err:
                    logger.warning(f"Error refreshing status {view_key}: {err}")

    def _switch_language(self, lang_code: str):
        self.translator.set_language(lang_code)
        self.settings_service.set_active_language(lang_code, operator_username=self.current_user.username)
        self._apply_active_language()

    def _apply_active_language(self):
        lang = self.translator.active_language
        if lang == "ar":
            self.setLayoutDirection(Qt.RightToLeft)
        else:
            self.setLayoutDirection(Qt.LeftToRight)

        # Translate legacy literal labels before refreshing keyed navigation labels.
        # The original text is retained per widget so switching back also works.
        self._translate_widget_tree()

        # Update Sidebar Nav labels from stable translation keys.
        for key, trans_key, default_lbl in self.nav_items:
            btn = self.nav_buttons.get(key)
            if btn:
                btn.setText(self.translator.get(trans_key, default_lbl))

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Show and isinstance(watched, QDialog):
            self._translate_widget_tree(watched)
        return super().eventFilter(watched, event)

    def _translate_widget_tree(self, root=None) -> None:
        """Translate literal widget text and combo-box items in a UI tree."""
        root = root or self
        for widget in root.findChildren(QWidget):
            # Translate UI chrome only. User-entered values in editable controls
            # (country names, currency symbols, company data, notes, amounts) must
            # never be treated as translatable labels or moved between language fields.
            is_user_value = any(
                widget.inherits(class_name)
                for class_name in ("QLineEdit", "QTextEdit", "QPlainTextEdit", "QSpinBox", "QDoubleSpinBox", "QDateEdit")
            )
            if not is_user_value and hasattr(widget, "text") and hasattr(widget, "setText"):
                try:
                    current = widget.text()
                    source = widget.property("_i18n_source_text")
                    if not isinstance(source, str):
                        source = current
                        widget.setProperty("_i18n_source_text", source)
                    translated = self.translator.translate_text(source)
                    if translated != current:
                        widget.setText(translated)
                except Exception:
                    pass
            if hasattr(widget, "placeholderText") and hasattr(widget, "setPlaceholderText"):
                try:
                    current = widget.placeholderText()
                    source = widget.property("_i18n_source_placeholder")
                    if not isinstance(source, str):
                        source = current
                        widget.setProperty("_i18n_source_placeholder", source)
                    translated = self.translator.translate_text(source)
                    if translated != current:
                        widget.setPlaceholderText(translated)
                except Exception:
                    pass
            if hasattr(widget, "count") and hasattr(widget, "itemText") and hasattr(widget, "setItemText"):
                try:
                    for index in range(widget.count()):
                        current = widget.itemText(index)
                        source_key = f"_i18n_source_item_{index}"
                        source = widget.property(source_key)
                        if not isinstance(source, str):
                            source = current
                            widget.setProperty(source_key, source)
                        translated = self.translator.translate_text(source)
                        if translated != current:
                            widget.setItemText(index, translated)
                except Exception:
                    pass
            if hasattr(widget, "columnCount") and hasattr(widget, "horizontalHeaderItem"):
                try:
                    sources = getattr(widget, "_i18n_source_headers", None)
                    if not isinstance(sources, list) or len(sources) != widget.columnCount():
                        sources = []
                        for index in range(widget.columnCount()):
                            item = widget.horizontalHeaderItem(index)
                            sources.append(item.text() if item is not None else "")
                        setattr(widget, "_i18n_source_headers", sources)
                    for index, source in enumerate(sources):
                        item = widget.horizontalHeaderItem(index)
                        if item is not None and isinstance(source, str):
                            item.setText(self.translator.translate_text(source))
                except Exception:
                    pass
            if hasattr(widget, "title") and hasattr(widget, "setTitle"):
                try:
                    current = widget.title()
                    source = widget.property("_i18n_source_title")
                    if not isinstance(source, str):
                        source = current
                        widget.setProperty("_i18n_source_title", source)
                    translated = self.translator.translate_text(source)
                    if translated != current:
                        widget.setTitle(translated)
                except Exception:
                    pass
