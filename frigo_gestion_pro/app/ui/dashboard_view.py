"""
Executive Dashboard View
"""
from typing import Optional
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.services.chamber_service import ChamberService
from frigo_gestion_pro.app.services.report_service import ReportService
from frigo_gestion_pro.app.services.storage_service import StorageService
from frigo_gestion_pro.app.ui.widgets.header import PageHeader
from frigo_gestion_pro.app.ui.widgets.kpi_card import KPICard
from frigo_gestion_pro.app.utils.helpers import format_currency, currency_label, format_weight


class DashboardView(QWidget):
    """Real-time operational overview with KPIs, chamber visual occupancy bars, and recent transactions."""

    def __init__(
        self,
        report_service: ReportService,
        chamber_service: ChamberService,
        storage_service: StorageService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.report_service = report_service
        self.chamber_service = chamber_service
        self.storage_service = storage_service
        self.translator = get_translator()

        self._setup_ui()
        self.refresh_data()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header
        self.header = PageHeader(
            title=self.translator.get("menu_dashboard"),
            subtitle="Vue globale d'exploitation, taux d'occupation et indicateurs financiers",
            buttons=[
                ("Actualiser / تحديث", "secondary", self.refresh_data),
            ],
        )
        main_layout.addWidget(self.header)

        # Scroll Area for Content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        self.content_layout = QVBoxLayout(container)
        self.content_layout.setContentsMargins(20, 20, 20, 20)
        self.content_layout.setSpacing(20)

        # 1. KPI Grid
        self.kpi_grid = QGridLayout()
        self.kpi_grid.setSpacing(12)

        self.kpi_occupancy = KPICard(self.translator.get("kpi_occupancy_rate"), "0 %", accent_color="#2563EB")
        self.kpi_stored_wt = KPICard(self.translator.get("kpi_stored_weight"), "0 kg", accent_color="#059669")
        self.kpi_stored_boxes = KPICard(self.translator.get("kpi_stored_boxes"), "0", accent_color="#D97706")
        self.kpi_active_lots = KPICard(self.translator.get("kpi_active_lots"), "0", accent_color="#7C3AED")

        self.kpi_revenue = KPICard(self.translator.get("kpi_total_revenue"), f"0 {currency_label()}", accent_color="#2563EB")
        self.kpi_collected = KPICard(self.translator.get("kpi_total_collected"), f"0 {currency_label()}", accent_color="#059669")
        self.kpi_receivables = KPICard(self.translator.get("kpi_receivables"), f"0 {currency_label()}", accent_color="#DC2626")
        self.kpi_expenses = KPICard(self.translator.get("kpi_total_expenses"), f"0 {currency_label()}", accent_color="#F59E0B")
        self.kpi_net_profit = KPICard(self.translator.get("kpi_net_profit"), f"0 {currency_label()}", accent_color="#0D9488")

        self.kpi_grid.addWidget(self.kpi_occupancy, 0, 0)
        self.kpi_grid.addWidget(self.kpi_stored_wt, 0, 1)
        self.kpi_grid.addWidget(self.kpi_stored_boxes, 0, 2)
        self.kpi_grid.addWidget(self.kpi_active_lots, 0, 3)

        self.kpi_grid.addWidget(self.kpi_revenue, 1, 0)
        self.kpi_grid.addWidget(self.kpi_collected, 1, 1)
        self.kpi_grid.addWidget(self.kpi_receivables, 1, 2)
        self.kpi_grid.addWidget(self.kpi_expenses, 2, 0)
        self.kpi_grid.addWidget(self.kpi_net_profit, 2, 1)

        self.content_layout.addLayout(self.kpi_grid)

        # 2. Chamber Occupancy Gauges Frame
        self.chambers_frame = QFrame()
        self.chambers_frame.setObjectName("cardContainer")
        self.chambers_layout = QVBoxLayout(self.chambers_frame)
        self.chambers_layout.setSpacing(12)

        lbl_chamb_title = QLabel(self.translator.translate_text("Taux d'Occupation des Chambres Froides / حالة إشغال الغرف"))
        lbl_chamb_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #0F172A;")
        self.chambers_layout.addWidget(lbl_chamb_title)

        self.chambers_bars_container = QVBoxLayout()
        self.chambers_layout.addLayout(self.chambers_bars_container)

        self.content_layout.addWidget(self.chambers_frame)

        # 3. Active Batches Table Preview
        self.table_frame = QFrame()
        self.table_frame.setObjectName("cardContainer")
        table_layout = QVBoxLayout(self.table_frame)
        table_layout.setSpacing(10)

        lbl_tbl_title = QLabel(self.translator.translate_text("Lots Récemment Stockés / الحصص المخزنة مؤخراً"))
        lbl_tbl_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #0F172A;")
        table_layout.addWidget(lbl_tbl_title)

        self.tbl_batches = QTableWidget()
        self.tbl_batches.setColumnCount(7)
        self.tbl_batches.setHorizontalHeaderLabels([
            self.translator.translate_text("N° Lot"),
            self.translator.translate_text("Client"),
            self.translator.translate_text("Produit"),
            self.translator.translate_text("Chambre"),
            self.translator.translate_text("Date Entrée"),
            self.translator.translate_text("Poids Restant (kg)"),
            "Caisses",
        ])
        self.tbl_batches.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_batches.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_batches.setFixedHeight(220)
        table_layout.addWidget(self.tbl_batches)

        self.content_layout.addWidget(self.table_frame)
        self.content_layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def refresh_data(self):
        """Reloads metrics, chamber progress bars, and batch table."""
        try:
            metrics = self.report_service.get_kpi_dashboard_metrics()
            self.kpi_occupancy.set_value(f"{metrics.get('occupancy_rate_percentage', 0.0):.1f} %")
            self.kpi_stored_wt.set_value(format_weight(metrics.get("stored_weight_kg", 0.0)))
            self.kpi_stored_boxes.set_value(f"{metrics.get('stored_boxes', 0):,}")
            self.kpi_active_lots.set_value(str(metrics.get("active_lots_count", 0)))

            self.kpi_revenue.set_value(format_currency(metrics.get("total_invoiced_revenue", 0.0)))
            self.kpi_collected.set_value(format_currency(metrics.get("total_collected_payments", 0.0)))
            self.kpi_receivables.set_value(format_currency(metrics.get("total_outstanding_receivables", 0.0)))
            self.kpi_expenses.set_value(format_currency(metrics.get("total_expenses", 0.0)))
            self.kpi_net_profit.set_value(format_currency(metrics.get("net_profit", 0.0)))

            # Clear and repopulate chamber progress bars
            while self.chambers_bars_container.count():
                child = self.chambers_bars_container.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

            chambers_report = self.chamber_service.get_chamber_occupancy_report()
            for ch in chambers_report:
                row_widget = QWidget()
                r_layout = QHBoxLayout(row_widget)
                r_layout.setContentsMargins(0, 4, 0, 4)

                lbl_name = QLabel(f"<b>{ch['code']}</b> ({ch['name']})")
                lbl_name.setFixedWidth(140)

                bar = QProgressBar()
                rate = int(min(100, max(0, ch.get("occupancy_rate_percentage", 0.0))))
                bar.setValue(rate)
                bar.setFixedHeight(18)
                bar.setTextVisible(True)
                bar.setFormat(f"{rate}% ({format_weight(ch['current_weight_kg'])} / {format_weight(ch['capacity_kg'])})")

                # Dynamic color based on capacity
                if rate >= 90:
                    bar.setStyleSheet("QProgressBar::chunk { background-color: #DC2626; border-radius: 3px; }")
                elif rate >= 70:
                    bar.setStyleSheet("QProgressBar::chunk { background-color: #D97706; border-radius: 3px; }")
                else:
                    bar.setStyleSheet("QProgressBar::chunk { background-color: #059669; border-radius: 3px; }")

                r_layout.addWidget(lbl_name)
                r_layout.addWidget(bar)
                self.chambers_bars_container.addWidget(row_widget)

            # Batches Table
            batches = self.storage_service.get_active_batches()
            self.tbl_batches.setRowCount(len(batches))
            for row, b in enumerate(batches[:10]):  # Top 10
                self.tbl_batches.setItem(row, 0, QTableWidgetItem(b.batch_number))
                self.tbl_batches.setItem(row, 1, QTableWidgetItem(b.customer.name))
                self.tbl_batches.setItem(row, 2, QTableWidgetItem(b.product.name))
                self.tbl_batches.setItem(row, 3, QTableWidgetItem(b.chamber.code))
                self.tbl_batches.setItem(row, 4, QTableWidgetItem(str(b.entry_date)))
                self.tbl_batches.setItem(row, 5, QTableWidgetItem(format_weight(b.remaining_weight_kg)))
                self.tbl_batches.setItem(row, 6, QTableWidgetItem(str(b.remaining_box_count)))

        except Exception as err:
            import traceback
            traceback.print_exc()
