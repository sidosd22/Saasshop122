"""
Frigo Gestion Pro - Professional Cold Storage Management Home & Welcome Hub
"""
from typing import Callable, Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from frigo_gestion_pro.app.config.settings import SYSTEM_SETTINGS
from frigo_gestion_pro.app.i18n.translator import get_translator
from frigo_gestion_pro.app.models.user import User
from frigo_gestion_pro.app.services.chamber_service import ChamberService
from frigo_gestion_pro.app.services.license_service import LicenseService
from frigo_gestion_pro.app.services.report_service import ReportService
from frigo_gestion_pro.app.services.settings_service import SettingsService
from frigo_gestion_pro.app.services.storage_service import StorageService
from frigo_gestion_pro.app.utils.helpers import format_currency, format_weight
from frigo_gestion_pro.app.utils.logger import logger
from frigo_gestion_pro.app.utils.assets import asset_path


class ActionTile(QFrame):
    """Modern interactive navigation tile for the home hub."""

    clicked = Signal(str)

    def __init__(
        self,
        key: str,
        title: str,
        subtitle: str,
        icon: str,
        color_accent: str = "#0284C7",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.key = key
        self.setObjectName("actionTile")
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(f"""
            QFrame#actionTile {{
                background-color: #102F50;
                border: 1px solid #347397;
                border-left: 4px solid {color_accent};
                border-radius: 8px;
                padding: 12px;
            }}
            QFrame#actionTile:hover {{
                background-color: #173A5B;
                border-color: {color_accent};
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(12)

        # Icon Label
        lbl_icon = QLabel(icon)
        lbl_icon.setStyleSheet(f"font-size: 24px; padding: 4px;")
        lbl_icon.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_icon)

        # Texts
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #FFFFFF; background: transparent;")
        text_layout.addWidget(self.lbl_title)

        self.lbl_sub = QLabel(subtitle)
        self.lbl_sub.setStyleSheet("font-size: 11px; color: #B9D7EA; background: transparent;")
        self.lbl_sub.setWordWrap(True)
        text_layout.addWidget(self.lbl_sub)

        layout.addLayout(text_layout)
        layout.addStretch()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.key)
        super().mousePressEvent(event)


class HomeView(QWidget):
    """
    Primary Welcome and Operations Launchpad for Frigo Gestion Pro.
    Displays company identity, software version, live license status,
    direct navigation to all business modules, and live warehouse stats.
    """

    navigate_requested = Signal(str)

    def __init__(
        self,
        current_user: User,
        settings_service: SettingsService,
        license_service: LicenseService,
        report_service: ReportService,
        chamber_service: ChamberService,
        storage_service: StorageService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.current_user = current_user
        self.settings_service = settings_service
        self.license_service = license_service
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

        # Scroll Area for Full Responsiveness
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background-color: #081B33; border: none; } QScrollArea > QWidget > QWidget { background-color: #081B33; }")

        container = QWidget()
        container.setStyleSheet("background-color: #081B33;")
        self.content_layout = QVBoxLayout(container)
        self.content_layout.setContentsMargins(24, 20, 24, 24)
        self.content_layout.setSpacing(18)

        # 1. Hero / Header Banner
        self.hero_frame = QFrame()
        self.hero_frame.setStyleSheet("""
            QFrame {
                background-color: #0F172A;
                border-radius: 12px;
                border: 1px solid #1E293B;
                padding: 16px 20px;
            }
        """)
        hero_layout = QHBoxLayout(self.hero_frame)
        hero_layout.setSpacing(20)

        # Left: App Brand & Company Name
        left_hero = QVBoxLayout()
        left_hero.setSpacing(4)

        self.lbl_app_brand = QLabel()
        self.lbl_app_brand.setMinimumHeight(72)
        self.lbl_app_brand.setStyleSheet("background: transparent;")
        logo = QPixmap(asset_path("frigo_manager_logo_dark.png"))
        if not logo.isNull():
            self.lbl_app_brand.setPixmap(logo.scaled(300, 78, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        left_hero.addWidget(self.lbl_app_brand)

        self.lbl_company = QLabel(self.translator.translate_text("Entreprise d'Entreposage Frigorifique & Logistique"))
        self.lbl_company.setStyleSheet("font-size: 14px; font-weight: 600; color: #FFFFFF;")
        left_hero.addWidget(self.lbl_company)

        self.lbl_subtitle = QLabel(self.translator.get("tagline", "Système de Gestion Commerciale des Entrepôts Frigorifiques"))
        self.lbl_subtitle.setStyleSheet("font-size: 12px; color: #94A3B8;")
        left_hero.addWidget(self.lbl_subtitle)

        hero_layout.addLayout(left_hero)
        hero_layout.addStretch()

        # Right: Badges (Version, License, User)
        right_hero = QVBoxLayout()
        right_hero.setSpacing(6)
        right_hero.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        # Version & License Badge
        badges_row = QHBoxLayout()
        badges_row.setSpacing(8)

        self.lbl_version_badge = QLabel(self.translator.t("app_version_badge", version=SYSTEM_SETTINGS.APP_VERSION))
        self.lbl_version_badge.setStyleSheet("""
            background-color: #1E293B;
            color: #38BDF8;
            font-size: 11px;
            font-weight: bold;
            padding: 4px 8px;
            border-radius: 6px;
            border: 1px solid #334155;
        """)

        self.lbl_license_badge = QLabel(self.translator.translate_text("🟢 Licence Active"))
        self.lbl_license_badge.setStyleSheet("""
            background-color: #064E3B;
            color: #34D399;
            font-size: 11px;
            font-weight: bold;
            padding: 4px 8px;
            border-radius: 6px;
            border: 1px solid #059669;
        """)

        badges_row.addWidget(self.lbl_version_badge)
        badges_row.addWidget(self.lbl_license_badge)
        right_hero.addLayout(badges_row)

        # User Info
        self.lbl_user_info = QLabel(f"👤 {self.translator.translate_text('Connecté:')} {self.current_user.full_name or self.current_user.username} ({self.current_user.role})")
        self.lbl_user_info.setStyleSheet("font-size: 12px; color: #CBD5E1;")
        right_hero.addWidget(self.lbl_user_info)

        hero_layout.addLayout(right_hero)
        self.content_layout.addWidget(self.hero_frame)

        # 2. Live Key Performance Indicators (Real SQLite Data)
        lbl_kpi_section = QLabel(self.translator.translate_text("Indicateurs Clés d'Exploitation / مؤشرات الأداء الحقيقية"))
        lbl_kpi_section.setStyleSheet("font-size: 14px; font-weight: bold; color: #E7F4FF; background: transparent; margin-top: 4px;")
        self.content_layout.addWidget(lbl_kpi_section)

        self.kpi_grid = QGridLayout()
        self.kpi_grid.setSpacing(12)

        self.card_occupancy = self._create_metric_card("Taux d'Occupation", "0 %", "#0284C7")
        self.card_weight = self._create_metric_card("Stock Total (kg)", "0 kg", "#059669")
        self.card_revenue = self._create_metric_card("Chiffre d'Affaires", "0 DA", "#2563EB")
        self.card_collected = self._create_metric_card("Total Encaissé", "0 DA", "#10B981")
        self.card_receivables = self._create_metric_card("Créances Clients", "0 DA", "#DC2626")
        self.card_lots = self._create_metric_card("Lots Actifs", "0", "#7C3AED")

        self.kpi_grid.addWidget(self.card_occupancy["widget"], 0, 0)
        self.kpi_grid.addWidget(self.card_weight["widget"], 0, 1)
        self.kpi_grid.addWidget(self.card_lots["widget"], 0, 2)
        self.kpi_grid.addWidget(self.card_revenue["widget"], 1, 0)
        self.kpi_grid.addWidget(self.card_collected["widget"], 1, 1)
        self.kpi_grid.addWidget(self.card_receivables["widget"], 1, 2)

        self.content_layout.addLayout(self.kpi_grid)

        # 3. Main Navigation Launchpad (Direct 1-Click Access to all Modules)
        lbl_nav_section = QLabel(self.translator.translate_text("Modules de Gestion & Navigation Rapide / وحدات التسيير والعمليات"))
        lbl_nav_section.setStyleSheet("font-size: 14px; font-weight: bold; color: #E7F4FF; background: transparent; margin-top: 6px;")
        self.content_layout.addWidget(lbl_nav_section)

        self.tiles_grid = QGridLayout()
        self.tiles_grid.setSpacing(12)

        tiles_data = [
            ("dashboard", self.translator.translate_text("Tableau de Bord"), self.translator.translate_text("Vue analytique, KPIs & graphiques"), "📊", "#0284C7"),
            ("customers", self.translator.translate_text("Clients & Déposants"), self.translator.translate_text("Comptes, soldes & coordonnées"), "👥", "#2563EB"),
            ("products", self.translator.translate_text("Produits & Tarifs"), self.translator.translate_text("Tarification par kg/jour, freinte"), "🍎", "#16A34A"),
            ("chambers", self.translator.translate_text("Chambres Froides"), self.translator.translate_text("Gestion capacité & températures"), "❄️", "#0891B2"),
            ("storage", self.translator.translate_text("Stock & Lots Actifs"), self.translator.translate_text("Traçabilité des lots et palettes"), "📦", "#D97706"),
            ("entries", self.translator.translate_text("Bons d'Entrée"), self.translator.translate_text("Réception, pesage & enregistrement"), "📥", "#059669"),
            ("exits", self.translator.translate_text("Bons de Sortie"), self.translator.translate_text("Calcul séjour, freinte & frais"), "📤", "#EA580C"),
            ("invoices", self.translator.translate_text("Factures Commerciales"), self.translator.translate_text("Facturation & état des dettes"), "🧾", "#4F46E5"),
            ("payments", self.translator.translate_text("Encaissements"), self.translator.translate_text("Paiements espèces, chèques & reçus"), "💵", "#10B981"),
            ("expenses", self.translator.translate_text("Charges & Dépenses"), self.translator.translate_text("Électricité, entretien, consommables"), "📉", "#E11D48"),
            ("employees", self.translator.translate_text("Personnel & Paie"), self.translator.translate_text("Employés, salaires et avances"), "👷", "#6366F1"),
            ("temperatures", self.translator.translate_text("Suivi Températures"), self.translator.translate_text("Relevés quotidiens & conformité"), "🌡️", "#06B6D4"),
            ("reports", self.translator.translate_text("Rapports & Exports"), self.translator.translate_text("Bilan comptable, PDF & Excel"), "📑", "#7C3AED"),
            ("backup", self.translator.translate_text("Sauvegardes Base"), self.translator.translate_text("Sécurité des données SQLite"), "💾", "#64748B"),
            ("settings", self.translator.translate_text("Paramètres Généraux"), self.translator.translate_text("Société, TVA, utilisateurs & rôles"), "⚙️", "#475569"),
            ("license", self.translator.translate_text("Licence Logiciel"), self.translator.translate_text("Activation & clé d'enregistrement"), "🔑", "#CA8A04"),
        ]

        row = 0
        col = 0
        max_cols = 4

        for key, title, subtitle, icon, color in tiles_data:
            tile = ActionTile(key, title, subtitle, icon, color)
            tile.clicked.connect(self._on_tile_clicked)
            self.tiles_grid.addWidget(tile, row, col)
            col += 1
            if col >= max_cols:
                col = 0
                row += 1

        self.content_layout.addLayout(self.tiles_grid)

        # 4. Chamber Visual State Preview
        self.chambers_box = QFrame()
        self.chambers_box.setObjectName("cardContainer")
        self.chambers_box.setStyleSheet("""
            QFrame#cardContainer {
                background-color: #0E2948;
                border: 1px solid #347397;
                border-radius: 8px;
                padding: 14px;
            }
        """)
        chamb_layout = QVBoxLayout(self.chambers_box)
        chamb_layout.setSpacing(10)

        lbl_chamb = QLabel(self.translator.translate_text("État des Chambres Froides en Temps Réel / حالة الغرف التبريدية"))
        lbl_chamb.setStyleSheet("font-size: 13px; font-weight: bold; color: #E7F4FF; background: transparent;")
        chamb_layout.addWidget(lbl_chamb)

        self.chambers_container = QVBoxLayout()
        self.chambers_container.setSpacing(8)
        chamb_layout.addLayout(self.chambers_container)

        self.content_layout.addWidget(self.chambers_box)
        self.content_layout.addStretch()

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def _create_metric_card(self, title: str, initial_value: str, accent_color: str) -> dict:
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: #0E2948;
                border: 1px solid #347397;
                border-top: 3px solid {accent_color};
                border-radius: 8px;
                padding: 12px 14px;
            }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("font-size: 11px; font-weight: 600; color: #B9D7EA; background: transparent; text-transform: uppercase;")
        layout.addWidget(lbl_t)

        lbl_v = QLabel(initial_value)
        lbl_v.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {accent_color};")
        layout.addWidget(lbl_v)

        return {"widget": card, "title_lbl": lbl_t, "value_lbl": lbl_v}

    def _on_tile_clicked(self, key: str):
        self.navigate_requested.emit(key)

    def refresh_data(self):
        """Fetches real operational metrics and system configuration from SQLite."""
        try:
            # 1. Update Company & License header info
            company_name = self.settings_service.get_setting("company_name", "SARL FRIGO LOGISTIQUE")
            self.lbl_company.setText(str(company_name))

            # License status
            lic_valid, lic_data = self.license_service.verify_active_license()
            # Defensive normalization keeps the UI stable with legacy/mock license providers.
            if not isinstance(lic_data, dict):
                lic_data = {}
            if lic_valid:
                lic_type = lic_data.get("license_type", "ENTERPRISE")
                self.lbl_license_badge.setText(f"🟢 Licence: {lic_type}")
                self.lbl_license_badge.setStyleSheet("""
                    background-color: #064E3B;
                    color: #34D399;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 4px 8px;
                    border-radius: 6px;
                    border: 1px solid #059669;
                """)
            else:
                self.lbl_license_badge.setText(self.translator.translate_text("🔒 Licence requise"))
                self.lbl_license_badge.setStyleSheet("""
                    background-color: #78350F;
                    color: #FDE047;
                    font-size: 11px;
                    font-weight: bold;
                    padding: 4px 8px;
                    border-radius: 6px;
                    border: 1px solid #D97706;
                """)

            # 2. Update KPI Cards
            metrics = self.report_service.get_kpi_dashboard_metrics()
            if not isinstance(metrics, dict):
                metrics = {}
            self.card_occupancy["value_lbl"].setText(f"{metrics.get('occupancy_rate_percentage', 0.0):.1f} %")
            self.card_weight["value_lbl"].setText(format_weight(metrics.get("stored_weight_kg", 0.0)))
            self.card_lots["value_lbl"].setText(str(metrics.get("active_lots_count", 0)))
            self.card_revenue["value_lbl"].setText(format_currency(metrics.get("total_invoiced_revenue", 0.0)))
            self.card_collected["value_lbl"].setText(format_currency(metrics.get("total_collected_payments", 0.0)))
            self.card_receivables["value_lbl"].setText(format_currency(metrics.get("total_outstanding_receivables", 0.0)))

            # 3. Update Chamber Occupancy Bars
            while self.chambers_container.count():
                child = self.chambers_container.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

            chambers = self.chamber_service.get_chamber_occupancy_report()
            if not chambers:
                lbl_empty = QLabel(self.translator.translate_text("Aucune chambre froide configurée."))
                lbl_empty.setStyleSheet("color: #64748B; font-style: italic;")
                self.chambers_container.addWidget(lbl_empty)
            else:
                for ch in chambers:
                    if not isinstance(ch, dict):
                        ch = ch.to_dict() if hasattr(ch, "to_dict") else {}
                    row = QWidget()
                    r_l = QHBoxLayout(row)
                    r_l.setContentsMargins(0, 2, 0, 2)
                    r_l.setSpacing(10)

                    code_lbl = QLabel(f"<b>{ch.get('code', '')}</b> - {ch.get('name', '')}")
                    code_lbl.setFixedWidth(180)
                    r_l.addWidget(code_lbl)

                    p_bar = QProgressBar()
                    rate = float(ch.get("occupancy_rate_percentage", 0.0))
                    p_bar.setValue(int(min(100, max(0, rate))))
                    p_bar.setTextVisible(True)
                    p_bar.setFormat(f"{rate:.1f}%")
                    p_bar.setFixedHeight(18)

                    if rate >= 90:
                        p_bar.setStyleSheet("QProgressBar::chunk { background-color: #DC2626; border-radius: 3px; }")
                    elif rate >= 70:
                        p_bar.setStyleSheet("QProgressBar::chunk { background-color: #D97706; border-radius: 3px; }")
                    else:
                        p_bar.setStyleSheet("QProgressBar::chunk { background-color: #0284C7; border-radius: 3px; }")
                    r_l.addWidget(p_bar)

                    occ_lbl = QLabel(f"{format_weight(ch.get('current_occupancy_kg', 0.0))} / {format_weight(ch.get('capacity_kg', 0.0))}")
                    occ_lbl.setStyleSheet("font-size: 11px; color: #475569;")
                    r_l.addWidget(occ_lbl)

                    temp_lbl = QLabel(f"Temp: {ch.get('temp_min_c', 0)}°C à {ch.get('temp_max_c', 4)}°C")
                    temp_lbl.setStyleSheet("font-size: 11px; color: #0284C7; font-weight: 500;")
                    r_l.addWidget(temp_lbl)

                    self.chambers_container.addWidget(row)

        except Exception as e:
            logger.exception("HomeView refresh failed: %s", e)
