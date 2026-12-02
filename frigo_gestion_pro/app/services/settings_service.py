import json
"""
System Configuration & Company Profile Management Service
Provides persistent storage, multi-country regional settings,
tax configuration with fiscal disclaimers, and audit logging.
"""
from typing import Any, Dict, List, Optional
from frigo_gestion_pro.app.config.countries import CountryConfig, CountryRegistry
from frigo_gestion_pro.app.database.connection import DatabaseManager
from frigo_gestion_pro.app.models.audit import AuditLog
from frigo_gestion_pro.app.repositories.audit_repository import AuditRepository
from frigo_gestion_pro.app.repositories.settings_repository import SettingsRepository
from frigo_gestion_pro.app.security.permissions import Permissions, require_permission
from frigo_gestion_pro.app.utils.helpers import configure_formatting_context
from frigo_gestion_pro.app.utils.logger import logger


class SettingsService:
    """Provides access and updates to system key-value preferences and multi-country profiles."""

    DEFAULT_SETTINGS = {
        "country_code": "DZ",
        "country_name": "Algérie",
        "country_name_fr": "Algérie",
        "country_name_ar": "الجزائر",
        "country_name_en": "Algeria",
        "company_name": "SARL FRIGO MANAGER",
        "company_address": "Zone d'Activité et Logistique Frigorifique",
        "company_phone": "+213 (0) 550 00 00 00",
        "company_email": "contact@frigogestion.dz",
        "currency_code": "DZD",
        "currency_symbol_fr": "DA",
        "currency_symbol_ar": "د.ج",
        "currency_symbol_en": "DZD",
        "default_tax_rate": "19.0",
        "tax_name": "TVA",
        "tax_verified_locally": "false",
        "tax_disclaimer": "Taux indicatif standard. Règle fiscale locale à vérifier impérativement selon le régime et la loi de finances en vigueur.",
        "default_freinte_rate": "2.0",
        "custom_countries_json": "[]",
        "active_language": "fr",
        "date_format": "DD/MM/YYYY",
        "decimal_separator": ",",
        "thousands_separator": " ",
        "invoice_prefix_format": "FACT-DZ-{YEAR}-",
        "backup_auto_daily": "true",
        "backup_retention_days": "30",
        # Default Algerian Legal fields (custom fields populated dynamically per country)
        "company_rc": "16/00-1234567B20",
        "company_nif": "002016123456789",
        "company_nis": "123456789012345",
        "company_ai": "16010001234",
    }

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.settings_repo = SettingsRepository()
        self.audit_repo = AuditRepository()
        self._ensure_defaults_seeded()
        self.load_custom_countries()
        self._sync_formatting_context()

    def _sync_formatting_context(self) -> None:
        """Propagates active currency and formatting parameters to global helper engine."""
        try:
            cur_code = self.get_setting("currency_code", "DZD")
            cur_fr = self.get_setting("currency_symbol_fr", "DA")
            cur_ar = self.get_setting("currency_symbol_ar", "د.ج")
            cur_en = self.get_setting("currency_symbol_en", cur_code or "DZD")
            dt_fmt = self.get_setting("date_format", "DD/MM/YYYY")
            dec_sep = self.get_setting("decimal_separator", ",")
            th_sep = self.get_setting("thousands_separator", " ")
            active_language = self.get_setting("active_language", "fr")
            configure_formatting_context(
                currency_code=cur_code,
                currency_symbol_fr=cur_fr,
                currency_symbol_ar=cur_ar,
                currency_symbol_en=cur_en,
                date_format=dt_fmt,
                decimal_separator=dec_sep,
                thousands_separator=th_sep,
                active_language=active_language,
            )
        except Exception as err:
            logger.warning(f"Error synchronizing formatting context: {err}")

    def _ensure_defaults_seeded(self) -> None:
        """Seeds default key-value configurations if missing."""
        try:
            with self.db.session_scope() as session:
                for key, val in self.DEFAULT_SETTINGS.items():
                    existing = self.settings_repo.get_value(session, key)
                    if existing is None:
                        cat = "COMPANY" if key.startswith("company_") else "GENERAL"
                        self.settings_repo.set_value(session, key, val, category=cat)
        except Exception as err:
            logger.warning(f"Error while checking/seeding default settings: {err}")

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Retrieves a configuration value by key."""
        with self.db.session_scope() as session:
            val = self.settings_repo.get_value(session, key)
            if val is not None:
                return val
            return default if default is not None else self.DEFAULT_SETTINGS.get(key)

    def _persist_setting(
        self,
        key: str,
        value: str,
        category: str = "GENERAL",
        description: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> None:
        """Unguarded persistence used by preference writers that are open to every role."""
        with self.db.session_scope() as session:
            self.settings_repo.set_value(session, key, value, category=category, description=description)
            audit = AuditLog(
                username=operator_username,
                action="UPDATE_SETTING",
                entity="SETTING",
                entity_id=key,
                details=f"Setting '{key}' set to '{value}'",
            )
            self.audit_repo.add(session, audit)
        self._sync_formatting_context()

    @require_permission(Permissions.SETTINGS_EDIT)
    def save_setting(
        self,
        key: str,
        value: str,
        category: str = "GENERAL",
        description: Optional[str] = None,
        operator_username: str = "SYSTEM",
    ) -> None:
        """Saves a single key-value setting with audit trail."""
        with self.db.session_scope() as session:
            self.settings_repo.set_value(session, key, value, category=category, description=description)
            audit = AuditLog(
                username=operator_username,
                action="UPDATE_SETTING",
                entity="SETTING",
                entity_id=key,
                details=f"Setting '{key}' set to '{value}'",
            )
            self.audit_repo.add(session, audit)
        self._sync_formatting_context()

    @require_permission(Permissions.SETTINGS_EDIT)
    def save_settings_bulk(
        self,
        settings_dict: Dict[str, str],
        category: str = "GENERAL",
        operator_username: str = "SYSTEM",
    ) -> None:
        """Saves multiple settings atomically.

        Low-level primitive — intentionally NOT permission-gated because it
        is also used by `set_active_language`/`set_country` during the
        pre-authentication first-run setup wizard. Admin-driven configuration
        screens must call `save_admin_settings` instead, which enforces
        SETTINGS_EDIT before delegating here.
        """
        with self.db.session_scope() as session:
            for key, val in settings_dict.items():
                self.settings_repo.set_value(session, key, str(val), category=category)
            audit = AuditLog(
                username=operator_username,
                action="UPDATE_SETTINGS_BULK",
                entity="SETTINGS",
                entity_id=category,
                details=f"Updated {len(settings_dict)} settings in category '{category}'",
            )
            self.audit_repo.add(session, audit)
            logger.info(f"Bulk settings updated: {list(settings_dict.keys())}")
        self._sync_formatting_context()

    @require_permission(Permissions.SETTINGS_EDIT)
    def save_admin_settings(
        self,
        settings_dict: Dict[str, str],
        category: str = "GENERAL",
        operator_username: str = "SYSTEM",
    ) -> None:
        """Gated entry point for admin-driven configuration changes
        (company profile, tax/currency/country settings screen)."""
        self.save_settings_bulk(settings_dict, category=category, operator_username=operator_username)

    def get_all_settings(self) -> Dict[str, str]:
        """Returns all configuration key-values as a dictionary."""
        with self.db.session_scope() as session:
            db_settings = self.settings_repo.get_all_as_dict(session)
            merged = dict(self.DEFAULT_SETTINGS)
            merged.update(db_settings)
            return merged

    # -------------------------------------------------------------------------
    # MULTI-COUNTRY CONFIGURATION API
    # -------------------------------------------------------------------------

    def load_custom_countries(self) -> None:
        """Load user-created country profiles from persistent settings into the registry."""
        raw = self.get_setting("custom_countries_json", "[]") or "[]"
        try:
            items = json.loads(raw)
        except (TypeError, ValueError, json.JSONDecodeError):
            logger.warning("Invalid custom_countries_json; ignoring corrupted custom profiles.")
            return
        if not isinstance(items, list):
            return
        from frigo_gestion_pro.app.config.countries import CountryConfig
        for item in items:
            if not isinstance(item, dict) or not item.get("code"):
                continue
            try:
                CountryRegistry.register_country(CountryConfig(
                    code=str(item["code"]).upper(),
                    name_fr=str(item.get("name_fr") or item["code"]),
                    name_ar=str(item.get("name_ar") or item.get("name_fr") or item["code"]),
                    name_en=str(item.get("name_en") or item.get("name_fr") or item["code"]),
                    currency_code=str(item.get("currency_code") or ""),
                    currency_symbol_fr=str(item.get("currency_symbol_fr") or item.get("currency_code") or ""),
                    currency_symbol_ar=str(item.get("currency_symbol_ar") or item.get("currency_symbol_fr") or ""),
                    currency_symbol_en=str(item.get("currency_symbol_en") or item.get("currency_symbol_fr") or ""),
                    supported_languages=list(item.get("supported_languages") or ["fr", "ar", "en"]),
                    default_language=str(item.get("default_language") or "fr"),
                    date_format=str(item.get("date_format") or "DD/MM/YYYY"),
                    decimal_separator=str(item.get("decimal_separator") or ","),
                    thousands_separator=str(item.get("thousands_separator") or " "),
                    tax_name=str(item.get("tax_name") or "VAT"),
                    suggested_tax_rate=float(item.get("suggested_tax_rate") or 0),
                    tax_disclaimer=str(item.get("tax_disclaimer") or "Verify local tax rules before use."),
                    invoice_prefix_format=str(item.get("invoice_prefix_format") or f"FACT-{str(item['code']).upper()}-{{YEAR}}-"),
                    phone_country_code=str(item.get("phone_country_code") or ""),
                    is_custom=True,
                ))
            except (TypeError, ValueError, KeyError) as err:
                logger.warning(f"Skipping invalid custom country profile: {err}")

    @require_permission(Permissions.SETTINGS_EDIT)
    def save_custom_country(self, config: CountryConfig, operator_username: str = "SYSTEM") -> None:
        """Persist a custom country profile so it survives application restarts."""
        self.load_custom_countries()
        existing_raw = self.get_setting("custom_countries_json", "[]") or "[]"
        try:
            items = json.loads(existing_raw)
        except (TypeError, ValueError, json.JSONDecodeError):
            items = []
        if not isinstance(items, list):
            items = []
        data = config.to_dict()
        data["is_custom"] = True
        replaced = False
        for idx, item in enumerate(items):
            if isinstance(item, dict) and str(item.get("code", "")).upper() == config.code.upper():
                items[idx] = data; replaced = True; break
        if not replaced:
            items.append(data)
        self.save_admin_settings({"custom_countries_json": json.dumps(items, ensure_ascii=False, separators=(",", ":"))}, category="GENERAL", operator_username=operator_username)
        CountryRegistry.register_country(config)

    def get_active_country_code(self) -> str:
        """Returns the current 2-letter ISO country code ('DZ', 'MA', 'MR', 'SN', etc.)."""
        return self.get_setting("country_code", "DZ") or "DZ"

    def get_country_config(self) -> CountryConfig:
        """Returns the CountryConfig instance for the currently active country."""
        code = self.get_active_country_code()
        return CountryRegistry.get_country(code, CountryRegistry.get_default_country())

    @require_permission(Permissions.SETTINGS_EDIT)
    def set_country(
        self,
        country_code: str,
        apply_presets: bool = True,
        operator_username: str = "SYSTEM",
    ) -> CountryConfig:
        """
        Switches the system's active country.
        If apply_presets is True, updates defaults for currency, tax rate,
        number/date formats, and invoice prefix format from the country preset.
        """
        code = country_code.upper().strip()
        config = CountryRegistry.get_country(code)
        if not config:
            config = CountryRegistry.get_default_country()
            code = config.code

        updates: Dict[str, str] = {
            "country_code": code,
            "country_name": config.name_fr,
            "country_name_fr": config.name_fr,
            "country_name_ar": config.name_ar,
            "country_name_en": config.name_en,
        }

        if apply_presets:
            updates.update({
                "currency_code": config.currency_code,
                "currency_symbol_fr": config.currency_symbol_fr,
                "currency_symbol_ar": config.currency_symbol_ar,
                "currency_symbol_en": config.currency_symbol_en,
                "default_tax_rate": str(config.suggested_tax_rate),
                "tax_name": config.tax_name,
                "tax_verified_locally": "false",  # User must verify in local setting
                "tax_disclaimer": config.tax_disclaimer,
                "date_format": config.date_format,
                "decimal_separator": config.decimal_separator,
                "thousands_separator": config.thousands_separator,
                "invoice_prefix_format": config.invoice_prefix_format,
            })

        self.save_settings_bulk(updates, category="GENERAL", operator_username=operator_username)
        return config

    def get_currency_code(self) -> str:
        """Returns ISO currency code (e.g., 'DZD', 'MAD', 'MRU', 'XOF', 'EGP', 'SAR')."""
        return self.get_setting("currency_code", "DZD") or "DZD"

    def get_currency_symbol(self, lang: Optional[str] = None) -> str:
        """Returns the appropriate currency symbol based on language."""
        if lang is None:
            lang = self.get_active_language()

        if lang == "ar":
            return self.get_setting("currency_symbol_ar", "د.ج") or "د.ج"
        elif lang == "en":
            return self.get_setting("currency_symbol_en", "DZD") or "DZD"
        return self.get_setting("currency_symbol_fr", "DA") or "DA"

    def get_date_format(self) -> str:
        """Returns the configured date display format ('DD/MM/YYYY', 'YYYY-MM-DD', etc.)."""
        return self.get_setting("date_format", "DD/MM/YYYY") or "DD/MM/YYYY"

    def get_number_format(self) -> Dict[str, str]:
        """Returns decimal and thousands separators."""
        return {
            "decimal_separator": self.get_setting("decimal_separator", ",") or ",",
            "thousands_separator": self.get_setting("thousands_separator", " ") or " ",
        }

    def get_invoice_prefix_format(self) -> str:
        """Returns the invoice prefix template (e.g. 'FACT-DZ-{YEAR}-')."""
        return self.get_setting("invoice_prefix_format", "FACT-{COUNTRY}-{YEAR}-") or "FACT-DZ-{YEAR}-"

    # -------------------------------------------------------------------------
    # COMPANY PROFILE & LEGAL IDENTIFIERS
    # -------------------------------------------------------------------------

    def get_company_profile(self) -> Dict[str, str]:
        """Returns standard company identification and dynamic country legal attributes."""
        all_s = self.get_all_settings()
        country_cfg = self.get_country_config()

        profile: Dict[str, str] = {
            "country_code": all_s.get("country_code", "DZ"),
            "country_name": all_s.get("country_name", country_cfg.name_fr),
            "country_name_fr": all_s.get("country_name_fr", country_cfg.name_fr),
            "country_name_ar": all_s.get("country_name_ar", country_cfg.name_ar),
            "country_name_en": all_s.get("country_name_en", country_cfg.name_en),
            "company_name": all_s.get("company_name", "FRIGO MANAGER"),
            "company_address": all_s.get("company_address", ""),
            "company_phone": all_s.get("company_phone", ""),
            "company_email": all_s.get("company_email", ""),
            "currency_code": all_s.get("currency_code", country_cfg.currency_code),
            "currency_symbol": self.get_currency_symbol(),
            "tax_name": all_s.get("tax_name", country_cfg.tax_name),
            "default_tax_rate": all_s.get("default_tax_rate", str(country_cfg.suggested_tax_rate)),
        }

        # Include all company_* legal keys stored in database
        for k, v in all_s.items():
            if k.startswith("company_"):
                profile[k] = v

        return profile

    @require_permission(Permissions.SETTINGS_EDIT)
    def save_company_profile(self, profile_data: Dict[str, str], operator_username: str = "SYSTEM") -> None:
        """Updates company header & legal mentions."""
        cleaned = {k: str(v).strip() for k, v in profile_data.items()}
        self.save_settings_bulk(cleaned, category="COMPANY", operator_username=operator_username)

    def get_active_language(self) -> str:
        """Returns current UI language code ('fr', 'ar', 'en')."""
        lang = self.get_setting("active_language", "fr") or "fr"
        return lang if lang in ("fr", "ar", "en") else "fr"

    def set_active_language(self, lang_code: str, operator_username: str = "SYSTEM") -> None:
        """Changes system language ('fr', 'ar', 'en')."""
        code = lang_code.lower().strip()
        if code not in ("fr", "ar", "en"):
            code = "fr"
        self._persist_setting("active_language", code, category="GENERAL", operator_username=operator_username)

    def get_tax_rate(self) -> float:
        """Returns the currently configured VAT/tax percentage."""
        try:
            val = self.get_setting("default_tax_rate", str(self.get_country_config().suggested_tax_rate))
            return float(val) if val is not None else float(self.get_country_config().suggested_tax_rate)
        except (ValueError, TypeError):
            return float(self.get_country_config().suggested_tax_rate)

    def is_tax_verified_locally(self) -> bool:
        """Returns whether the user has confirmed local tax verification."""
        val = self.get_setting("tax_verified_locally", "false")
        return str(val).lower() in ("true", "1", "yes")

    def get_default_freinte_rate(self) -> float:
        """Returns the natural loss rate (freinte) percentage."""
        try:
            val = self.get_setting("default_freinte_rate", "2.0")
            return float(val) if val is not None else 2.0
        except ValueError:
            return 2.0
