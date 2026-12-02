"""
Multi-Country Regional Configuration Registry for Frigo Gestion Pro
Provides extensible configurations for country legal profiles, currencies,
tax structures, number/date formatting, and numbering conventions.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class LegalFieldDefinition:
    """Definition of a statutory company registration field."""
    key: str
    label_fr: str
    label_ar: str
    label_en: str
    placeholder: str = ""
    required: bool = False
    description: str = ""

    def get_label(self, lang: str = "fr") -> str:
        if lang == "ar":
            return self.label_ar or self.label_fr
        elif lang == "en":
            return self.label_en or self.label_fr
        return self.label_fr


@dataclass
class CountryConfig:
    """Comprehensive Regional & Legal configuration for a supported country."""
    code: str  # ISO 3166-1 alpha-2 (e.g., 'DZ', 'MA', 'MR', 'SN', 'CI', 'CM', 'EG', 'SA')
    name_fr: str
    name_ar: str
    name_en: str
    currency_code: str  # ISO 4217 (e.g. 'DZD', 'MAD', 'MRU', 'XOF', 'EGP', 'SAR')
    currency_symbol_fr: str  # e.g. 'DA', 'DH', 'MRU', 'FCFA', 'EGP', 'SAR'
    currency_symbol_ar: str  # e.g. 'د.ج', 'د.م.', 'أ.م', 'ف.سيا', 'ج.م', 'ر.س'
    currency_symbol_en: str  # e.g. 'DZD', 'MAD', 'MRU', 'FCFA', 'EGP', 'SAR'
    supported_languages: List[str] = field(default_factory=lambda: ["fr", "ar", "en"])
    default_language: str = "fr"
    date_format: str = "DD/MM/YYYY"  # 'DD/MM/YYYY', 'YYYY-MM-DD', 'MM/DD/YYYY'
    decimal_separator: str = ","
    thousands_separator: str = " "
    tax_name: str = "TVA"  # 'TVA', 'VAT', 'ضريبة القيمة المضافة', 'Taxe'
    suggested_tax_rate: float = 19.0  # Indicative standard rate (must be verified locally)
    tax_disclaimer: str = (
        "Taux indicatif standard. Règle fiscale locale à vérifier impérativement selon le régime et la loi de finances en vigueur."
    )
    invoice_prefix_format: str = "FACT-{COUNTRY}-{YEAR}-"  # Pattern for invoices
    shipment_entry_prefix: str = "BE-{YEAR}-"
    shipment_exit_prefix: str = "BS-{YEAR}-"
    payment_receipt_prefix: str = "REC-{YEAR}-"
    expense_prefix: str = "DEP-{YEAR}-"
    legal_fields: List[LegalFieldDefinition] = field(default_factory=list)
    phone_country_code: str = ""
    is_custom: bool = False

    def get_name(self, lang: str = "fr") -> str:
        if lang == "ar":
            return self.name_ar or self.name_fr
        elif lang == "en":
            return self.name_en or self.name_fr
        return self.name_fr

    def get_currency_symbol(self, lang: str = "fr") -> str:
        if lang == "ar":
            return self.currency_symbol_ar or self.currency_code
        elif lang == "en":
            return self.currency_symbol_en or self.currency_code
        return self.currency_symbol_fr or self.currency_code

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "name_fr": self.name_fr,
            "name_ar": self.name_ar,
            "name_en": self.name_en,
            "currency_code": self.currency_code,
            "currency_symbol_fr": self.currency_symbol_fr,
            "currency_symbol_ar": self.currency_symbol_ar,
            "currency_symbol_en": self.currency_symbol_en,
            "supported_languages": self.supported_languages,
            "default_language": self.default_language,
            "date_format": self.date_format,
            "decimal_separator": self.decimal_separator,
            "thousands_separator": self.thousands_separator,
            "tax_name": self.tax_name,
            "suggested_tax_rate": self.suggested_tax_rate,
            "tax_disclaimer": self.tax_disclaimer,
            "invoice_prefix_format": self.invoice_prefix_format,
            "phone_country_code": self.phone_country_code,
            "is_custom": self.is_custom,
        }


class CountryRegistry:
    """
    Extensible Registry of Country Configurations.
    Allows dynamic addition of new countries without modifying core business logic.
    """

    _registry: Dict[str, CountryConfig] = {}

    @classmethod
    def register_country(cls, config: CountryConfig) -> None:
        """Registers or updates a country configuration in the runtime registry."""
        cls._registry[config.code.upper()] = config

    @classmethod
    def get_country(cls, code: str, default: Optional[CountryConfig] = None) -> Optional[CountryConfig]:
        """Retrieves a country configuration by its 2-letter ISO code."""
        if not code:
            return default or cls.get_default_country()
        return cls._registry.get(code.upper(), default or cls.get_default_country())

    @classmethod
    def get_all_countries(cls) -> List[CountryConfig]:
        """Returns the list of all registered country configurations."""
        return list(cls._registry.values())

    @classmethod
    def get_country_codes(cls) -> List[str]:
        return list(cls._registry.keys())

    @classmethod
    def get_default_country(cls) -> CountryConfig:
        return cls._registry.get("DZ", list(cls._registry.values())[0] if cls._registry else None)


# -------------------------------------------------------------------------
# INITIAL BUILT-IN COUNTRY PRESETS (8 Countries - Excluding Tunisia)
# -------------------------------------------------------------------------

# 1. ALGERIA (DZ)
CountryRegistry.register_country(
    CountryConfig(
        code="DZ",
        name_fr="Algérie",
        name_ar="الجزائر",
        name_en="Algeria",
        currency_code="DZD",
        currency_symbol_fr="DA",
        currency_symbol_ar="د.ج",
        currency_symbol_en="DZD",
        supported_languages=["fr", "ar", "en"],
        default_language="fr",
        date_format="DD/MM/YYYY",
        decimal_separator=",",
        thousands_separator=" ",
        tax_name="TVA",
        suggested_tax_rate=19.0,
        tax_disclaimer="Taux indicatif de 19% (ou 9% / exonéré selon régime agricole/frigorifique). À vérifier localement.",
        invoice_prefix_format="FACT-DZ-{YEAR}-",
        phone_country_code="+213",
        legal_fields=[
            LegalFieldDefinition("company_rc", "Registre du Commerce (RC)", "السجل التجاري (RC)", "Commercial Register (RC)", placeholder="16/00-1234567B20"),
            LegalFieldDefinition("company_nif", "Identifiant Fiscal (NIF)", "رقم التعريف الجبائي (NIF)", "Tax ID (NIF)", placeholder="002016123456789"),
            LegalFieldDefinition("company_nis", "Identifiant Statistique (NIS)", "رقم التعريف الإحصائي (NIS)", "Statistical ID (NIS)", placeholder="123456789012345"),
            LegalFieldDefinition("company_ai", "Article d'Imposition (AI)", "المادة الضريبية (AI)", "Tax Article (AI)", placeholder="16010001234"),
        ],
    )
)

# 2. MOROCCO (MA)
CountryRegistry.register_country(
    CountryConfig(
        code="MA",
        name_fr="Maroc",
        name_ar="المغرب",
        name_en="Morocco",
        currency_code="MAD",
        currency_symbol_fr="DH",
        currency_symbol_ar="د.م.",
        currency_symbol_en="MAD",
        supported_languages=["fr", "ar", "en"],
        default_language="fr",
        date_format="DD/MM/YYYY",
        decimal_separator=",",
        thousands_separator=" ",
        tax_name="TVA",
        suggested_tax_rate=20.0,
        tax_disclaimer="Taux normal indicatif de 20% (ou 10% / 14% selon prestation). À vérifier localement avec votre comptable agréé.",
        invoice_prefix_format="FACT-MA-{YEAR}-",
        phone_country_code="+212",
        legal_fields=[
            LegalFieldDefinition("company_rc", "Registre du Commerce (RC)", "السجل التجاري (RC)", "Commercial Register (RC)", placeholder="RC 123456 Casablanca"),
            LegalFieldDefinition("company_if", "Identifiant Fiscal (IF)", "التعريف الضريبي (IF)", "Tax Identifier (IF)", placeholder="12345678"),
            LegalFieldDefinition("company_ice", "Identifiant Commun de l'Entreprise (ICE)", "التعريف الموحد للمقاولة (ICE)", "Common Business ID (ICE)", placeholder="001234567000089"),
            LegalFieldDefinition("company_tp", "Taxe Professionnelle / Patente", "الضريبة المهنية (TP)", "Professional Tax (TP)", placeholder="34567890"),
        ],
    )
)

# 3. MAURITANIA (MR)
CountryRegistry.register_country(
    CountryConfig(
        code="MR",
        name_fr="Mauritanie",
        name_ar="موريتانيا",
        name_en="Mauritania",
        currency_code="MRU",
        currency_symbol_fr="MRU",
        currency_symbol_ar="أ.م",
        currency_symbol_en="MRU",
        supported_languages=["fr", "ar", "en"],
        default_language="fr",
        date_format="DD/MM/YYYY",
        decimal_separator=",",
        thousands_separator=" ",
        tax_name="TVA",
        suggested_tax_rate=16.0,
        tax_disclaimer="Taux standard indicatif de 16%. À vérifier selon le Code Général des Impôts mauritanien.",
        invoice_prefix_format="FACT-MR-{YEAR}-",
        phone_country_code="+222",
        legal_fields=[
            LegalFieldDefinition("company_rc", "Registre du Commerce (RC)", "السجل التجاري (RC)", "Commercial Register (RC)", placeholder="RC Nouakchott 12345"),
            LegalFieldDefinition("company_nif", "Numéro d'Identification Fiscale (NIF)", "رقم التعريف الجبائي (NIF)", "Tax ID (NIF)", placeholder="012345678"),
            LegalFieldDefinition("company_nni", "Numéro National d'Identification (NNI)", "الرقم الوطني للتعريف (NNI)", "National ID (NNI)", placeholder="1234567890"),
        ],
    )
)

# 4. SENEGAL (SN)
CountryRegistry.register_country(
    CountryConfig(
        code="SN",
        name_fr="Sénégal",
        name_ar="السنغال",
        name_en="Senegal",
        currency_code="XOF",
        currency_symbol_fr="FCFA",
        currency_symbol_ar="ف.سيا",
        currency_symbol_en="FCFA",
        supported_languages=["fr", "en", "ar"],
        default_language="fr",
        date_format="DD/MM/YYYY",
        decimal_separator=",",
        thousands_separator=" ",
        tax_name="TVA",
        suggested_tax_rate=18.0,
        tax_disclaimer="Taux normal indicatif de 18% (UEMOA). À vérifier localement selon le régime fiscal applicable.",
        invoice_prefix_format="FACT-SN-{YEAR}-",
        phone_country_code="+221",
        legal_fields=[
            LegalFieldDefinition("company_rccm", "Registre du Commerce (RCCM)", "السجل التجاري (RCCM)", "Trade Register (RCCM)", placeholder="SN.DKR.2024.B.1234"),
            LegalFieldDefinition("company_ninea", "Numéro NINEA", "رقم نينيا (NINEA)", "NINEA Number", placeholder="001234567 2V1"),
            LegalFieldDefinition("company_cofi", "Code Fiscal (COFI)", "الرمز الضريبي (COFI)", "Fiscal Code (COFI)", placeholder="1234567/A"),
        ],
    )
)

# 5. COTE D'IVOIRE (CI)
CountryRegistry.register_country(
    CountryConfig(
        code="CI",
        name_fr="Côte d’Ivoire",
        name_ar="ساحل العاج",
        name_en="Ivory Coast",
        currency_code="XOF",
        currency_symbol_fr="FCFA",
        currency_symbol_ar="ف.سيا",
        currency_symbol_en="FCFA",
        supported_languages=["fr", "en", "ar"],
        default_language="fr",
        date_format="DD/MM/YYYY",
        decimal_separator=",",
        thousands_separator=" ",
        tax_name="TVA",
        suggested_tax_rate=18.0,
        tax_disclaimer="Taux standard indicatif de 18% (UEMOA). À vérifier auprès de la Direction Générale des Impôts (DGI).",
        invoice_prefix_format="FACT-CI-{YEAR}-",
        phone_country_code="+225",
        legal_fields=[
            LegalFieldDefinition("company_rccm", "Registre du Commerce (RCCM)", "السجل التجاري (RCCM)", "Trade Register (RCCM)", placeholder="CI-ABJ-2024-B-12345"),
            LegalFieldDefinition("company_cc", "Compte Contribuable (CC)", "رقم حساب المكلف (CC)", "Taxpayer Account (CC)", placeholder="1234567 A"),
            LegalFieldDefinition("company_regime", "Régime d'Imposition", "النظام الضريبي", "Tax Regime", placeholder="RSI / RNI"),
        ],
    )
)

# 6. CAMEROON (CM)
CountryRegistry.register_country(
    CountryConfig(
        code="CM",
        name_fr="Cameroun",
        name_ar="الكاميرون",
        name_en="Cameroon",
        currency_code="XAF",
        currency_symbol_fr="FCFA",
        currency_symbol_ar="ف.سيا",
        currency_symbol_en="FCFA",
        supported_languages=["fr", "en"],
        default_language="fr",
        date_format="DD/MM/YYYY",
        decimal_separator=",",
        thousands_separator=" ",
        tax_name="TVA",
        suggested_tax_rate=19.25,
        tax_disclaimer="Taux légal indicatif de 19.25% (17.5% TVA + 10% CAC). À vérifier selon le Code Général des Impôts camerounais.",
        invoice_prefix_format="FACT-CM-{YEAR}-",
        phone_country_code="+237",
        legal_fields=[
            LegalFieldDefinition("company_rccm", "Registre du Commerce (RCCM)", "السجل التجاري (RCCM)", "Trade Register (RCCM)", placeholder="RC/DLA/2024/B/123"),
            LegalFieldDefinition("company_niu", "Numéro d'Identifiant Unique (NIU)", "المعرف الفريد (NIU)", "Unique ID Number (NIU)", placeholder="M012345678901A"),
            LegalFieldDefinition("company_centre_impots", "Centre des Impôts de rattachement", "مصلحة الضرائب التابع لها", "Tax Center", placeholder="CDI Douala 1"),
        ],
    )
)

# 7. EGYPT (EG)
CountryRegistry.register_country(
    CountryConfig(
        code="EG",
        name_fr="Égypte",
        name_ar="مصر",
        name_en="Egypt",
        currency_code="EGP",
        currency_symbol_fr="EGP",
        currency_symbol_ar="ج.م",
        currency_symbol_en="EGP",
        supported_languages=["ar", "en", "fr"],
        default_language="ar",
        date_format="DD/MM/YYYY",
        decimal_separator=".",
        thousands_separator=",",
        tax_name="ضريبة القيمة المضافة / VAT",
        suggested_tax_rate=14.0,
        tax_disclaimer="Taux général standard indicatif de 14% (مصلحة الضرائب المصرية ETA). À vérifier localement.",
        invoice_prefix_format="FACT-EG-{YEAR}-",
        phone_country_code="+20",
        legal_fields=[
            LegalFieldDefinition("company_cr", "السجل التجاري (CR)", "السجل التجاري (CR)", "Commercial Registration (CR)", placeholder="123456"),
            LegalFieldDefinition("company_trn", "البطاقة الضريبية (TRN)", "البطاقة الضريبية (TRN)", "Tax Registration Number (TRN)", placeholder="123-456-789"),
            LegalFieldDefinition("company_vat", "رقم التسجيل في ضريبة القيمة المضافة", "رقم التسجيل في ضريبة القيمة المضافة", "VAT Registration Number", placeholder="123456789"),
        ],
    )
)

# 8. SAUDI ARABIA (SA)
CountryRegistry.register_country(
    CountryConfig(
        code="SA",
        name_fr="Arabie Saoudite",
        name_ar="المملكة العربية السعودية",
        name_en="Saudi Arabia",
        currency_code="SAR",
        currency_symbol_fr="SAR",
        currency_symbol_ar="ر.س",
        currency_symbol_en="SAR",
        supported_languages=["ar", "en", "fr"],
        default_language="ar",
        date_format="YYYY-MM-DD",
        decimal_separator=".",
        thousands_separator=",",
        tax_name="ضريبة القيمة المضافة / VAT",
        suggested_tax_rate=15.0,
        tax_disclaimer="Taux standard indicatif de 15% (هيئة الزكاة والضريبة والجمارك ZATCA). À vérifier localement.",
        invoice_prefix_format="FACT-SA-{YEAR}-",
        phone_country_code="+966",
        legal_fields=[
            LegalFieldDefinition("company_cr", "السجل التجاري (CR)", "السجل التجاري (CR)", "Commercial Registration (CR)", placeholder="1010123456"),
            LegalFieldDefinition("company_vat", "الرقم الضريبي ZATCA (15 خانة)", "الرقم الضريبي ZATCA (15 خانة)", "ZATCA VAT Number (15 digits)", placeholder="300012345600003"),
            LegalFieldDefinition("company_national_address", "العنوان الوطني (National Address)", "العنوان الوطني (National Address)", "National Address", placeholder="Building 1234, Riyadh 12345"),
        ],
    )
)

# 9. LIBYA (LY)
CountryRegistry.register_country(
    CountryConfig(
        code="LY",
        name_fr="Libye",
        name_ar="ليبيا",
        name_en="Libya",
        currency_code="LYD",
        currency_symbol_fr="LYD",
        currency_symbol_ar="د.ل",
        currency_symbol_en="LYD",
        supported_languages=["ar", "en", "fr"],
        default_language="ar",
        date_format="DD/MM/YYYY",
        decimal_separator=".",
        thousands_separator=",",
        tax_name="ضريبة القيمة المضافة / VAT",
        suggested_tax_rate=0.0,
        tax_disclaimer="Taux fiscal indicatif non préconfiguré. Le régime fiscal libyen doit être vérifié localement avant facturation.",
        invoice_prefix_format="FACT-LY-{YEAR}-",
        phone_country_code="+218",
        legal_fields=[
            LegalFieldDefinition("company_cr", "السجل التجاري (CR)", "السجل التجاري (CR)", "Commercial Register (CR)", placeholder="123456"),
            LegalFieldDefinition("company_tax_id", "Numéro fiscal", "الرقم الضريبي", "Tax Identification Number", placeholder="123456789"),
        ],
    )
)

# 9. UNITED ARAB EMIRATES (AE)
CountryRegistry.register_country(
    CountryConfig(
        code="AE",
        name_fr="Émirats arabes unis",
        name_ar="الإمارات العربية المتحدة",
        name_en="United Arab Emirates",
        currency_code="AED",
        currency_symbol_fr="AED",
        currency_symbol_ar="د.إ",
        currency_symbol_en="AED",
        supported_languages=["ar", "en", "fr"],
        default_language="ar",
        date_format="DD/MM/YYYY",
        decimal_separator=".",
        thousands_separator=",",
        tax_name="ضريبة القيمة المضافة / VAT",
        suggested_tax_rate=5.0,
        tax_disclaimer="معدل إرشادي 5% لضريبة القيمة المضافة في الإمارات. يجب التحقق من قابلية التطبيق والتسجيل واللوائح المحلية مع مستشار ضريبي معتمد.",
        invoice_prefix_format="FACT-AE-{YEAR}-",
        phone_country_code="+971",
        legal_fields=[
            LegalFieldDefinition("company_trade_license", "Licence commerciale", "الرخصة التجارية", "Trade Licence", placeholder="Dubai-123456"),
            LegalFieldDefinition("company_trn", "Numéro fiscal (TRN)", "الرقم الضريبي (TRN)", "Tax Registration Number (TRN)", placeholder="100123456700003"),
            LegalFieldDefinition("company_emirate", "Émirat", "الإمارة", "Emirate", placeholder="Dubai / Abu Dhabi"),
        ],
    )
)


def localized_country_name(country) -> str:
    """Country name in the active interface language (falls back to French)."""
    from frigo_gestion_pro.app.i18n.translator import get_translator
    locale = get_translator().current_locale
    if locale == "ar" and getattr(country, "name_ar", ""):
        return country.name_ar
    if locale == "en" and getattr(country, "name_en", ""):
        return country.name_en
    return country.name_fr
