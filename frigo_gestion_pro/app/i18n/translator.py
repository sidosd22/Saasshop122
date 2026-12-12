"""
Internationalization (i18n) Engine with Arabic Reshaping Support
"""
import json
import os
import re
from typing import Any, Dict, Optional
from frigo_gestion_pro.app.config.settings import APP_PATHS
from frigo_gestion_pro.app.utils.logger import logger

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_ARABIC_SUPPORT = True
except ImportError:
    HAS_ARABIC_SUPPORT = False


_LITERAL_OVERRIDES = {
    "Enregistrer": {"fr": "Enregistrer", "ar": "حفظ", "en": "Save"},
    "Veuillez renseigner l'identifiant et le mot de passe.": {"fr": "Veuillez renseigner l'identifiant et le mot de passe.", "ar": "يرجى إدخال اسم المستخدم وكلمة المرور.", "en": "Please enter username and password."},
    "Sortir": {"fr": "Sortir", "ar": "إخراج", "en": "Release"},
    "✓ Sélectionné": {"fr": "✓ Sélectionné", "ar": "✓ تم التحديد", "en": "✓ Selected"},
    "TVA": {"fr": "TVA", "ar": "ضريبة القيمة المضافة", "en": "VAT"},
    "✓ LICENCE OFFICIELLE ACTIVE": {"fr": "✓ LICENCE OFFICIELLE ACTIVE", "ar": "✓ الترخيص الرسمي فعال", "en": "✓ OFFICIAL LICENSE ACTIVE"},
    "Illimitée": {"fr": "Illimitée", "ar": "غير محدودة", "en": "Unlimited"},
    "⚠ LICENCE INACTIVE": {"fr": "⚠ LICENCE INACTIVE", "ar": "⚠ الترخيص غير فعال", "en": "⚠ LICENSE INACTIVE"},
    "Activation requise": {"fr": "Activation requise", "ar": "التفعيل مطلوب", "en": "Activation required"},
    "Aucune licence active": {"fr": "Aucune licence active", "ar": "لا يوجد ترخيص فعال", "en": "No active license"},
    "Copié": {"fr": "Copié", "ar": "تم النسخ", "en": "Copied"},
    "Identifiant machine copié dans le presse-papiers !": {"fr": "Identifiant machine copié dans le presse-papiers !", "ar": "تم نسخ معرّف الجهاز إلى الحافظة!", "en": "Machine ID copied to clipboard!"},
    "FRIGO MANAGER": {"fr": "FRIGO MANAGER", "ar": "فريغو ماناجر", "en": "FRIGO MANAGER"},
    "Annuler": {"ar": "إلغاء", "en": "Cancel"},
    "Modifier": {"ar": "تعديل", "en": "Edit"},
    "Supprimer": {"fr": "Supprimer", "ar": "حذف", "en": "Delete"},
    "حذف": {"fr": "Supprimer", "ar": "حذف", "en": "Delete"},
    "Actualiser": {"ar": "تحديث", "en": "Refresh"},
    "Rafraîchir": {"ar": "تحديث", "en": "Refresh"},
    "Rechercher...": {"ar": "بحث...", "en": "Search..."},
    "Imprimer PDF": {"ar": "طباعة PDF", "en": "Print PDF"},
    "Reçu PDF": {"ar": "إيصال PDF", "en": "Receipt PDF"},
    "Enregistrer Règlement": {"ar": "حفظ التحصيل", "en": "Save Payment"},
    "Valider le Versement": {"ar": "تأكيد الدفع", "en": "Confirm Payment"},
    "Verser Salaire / Avance": {"ar": "دفع راتب / تسبيق", "en": "Pay Salary / Advance"},
    "Valider le Bon d’Entrée": {"ar": "تأكيد سند الدخول", "en": "Confirm Entry Slip"},
    "Valider le Bon de Sortie": {"ar": "تأكيد سند الخروج", "en": "Confirm Exit Slip"},
    "Émettre la Facture": {"ar": "إصدار الفاتورة", "en": "Issue Invoice"},
    "Générer Facture": {"ar": "إنشاء الفاتورة", "en": "Generate Invoice"},
    "Ajouter Ligne": {"ar": "إضافة سطر", "en": "Add Line"},
    "+ Ajouter Ligne Produit": {"ar": "+ إضافة سطر منتج", "en": "+ Add Product Line"},
    "Créer Utilisateur": {"ar": "إنشاء مستخدم", "en": "Create User"},
    "Modifier Mot de Passe": {"ar": "تعديل كلمة المرور", "en": "Change Password"},
    "Enregistrer Relevé": {"ar": "حفظ القراءة", "en": "Save Reading"},
    "Restaurer": {"ar": "استرجاع", "en": "Restore"},
    "Désactiver": {"ar": "تعطيل", "en": "Disable"},
    "Client Déposant *:": {"ar": "الزبون المودِع *:", "en": "Depositing Customer *:"},
    "Date d’Entrée:": {"ar": "تاريخ الدخول:", "en": "Entry Date:"},
    "Date de Sortie:": {"ar": "تاريخ الخروج:", "en": "Exit Date:"},
    "Client / Raison Sociale *:": {"ar": "الزبون / اسم الشركة *:", "en": "Customer / Company *:"},
    "Chauffeur / Véhicule:": {"ar": "السائق / المركبة:", "en": "Driver / Vehicle:"},
    "Mode de Paiement": {"ar": "طريقة الدفع", "en": "Payment Method"},
    "Montant (DZD)": {"ar": "المبلغ (دج)", "en": "Amount (DZD)"},
    "Actions": {"ar": "الإجراءات", "en": "Actions"},
    "Fiche Client / بيانات الزبون": {"fr": "Fiche Client", "ar": "بيانات الزبون", "en": "Customer Details"},
    "Nom ou Raison Sociale": {"fr": "Nom ou Raison Sociale", "ar": "الاسم أو الاسم التجاري", "en": "Name or Business Name"},
    "Nom / Raison Sociale *:": {"fr": "Nom / Raison Sociale *:", "ar": "الاسم / الاسم التجاري *:", "en": "Name / Business Name *:"},
    "Téléphone:": {"fr": "Téléphone:", "ar": "الهاتف:", "en": "Phone:"},
    "Nom Entreprise / Établissement": {"fr": "Nom Entreprise / Établissement", "ar": "اسم المؤسسة / الشركة", "en": "Company / Establishment Name"},
    "Entreprise:": {"fr": "Entreprise:", "ar": "الشركة:", "en": "Company:"},
    "NIF / RC / Identifiant fiscal": {"fr": "NIF / RC / Identifiant fiscal", "ar": "الرقم الجبائي / السجل التجاري", "en": "Tax ID / Business Register"},
    "NIF / RC:": {"fr": "NIF / RC:", "ar": "الرقم الجبائي / السجل التجاري:", "en": "Tax ID / Business Register:"},
    "Adresse géographique": {"fr": "Adresse géographique", "ar": "العنوان الجغرافي", "en": "Geographical Address"},
    "Adresse:": {"fr": "Adresse:", "ar": "العنوان:", "en": "Address:"},
    "Email:": {"fr": "Email:", "ar": "البريد الإلكتروني:", "en": "Email:"},
    "Remarques éventuelles": {"fr": "Remarques éventuelles", "ar": "ملاحظات إن وجدت", "en": "Optional Notes"},
    "Notes:": {"fr": "Notes:", "ar": "ملاحظات:", "en": "Notes:"},
    "Régler": {"fr": "Régler", "ar": "تسديد", "en": "Pay"},
    "Test Freinte Poids Net": {"fr": "Test Freinte Poids Net", "ar": "اختبار الفريت والوزن الصافي", "en": "Loss and Net Weight Test"},
    "Test Freinte & Poids Net": {"fr": "Test Freinte & Poids Net", "ar": "اختبار الفريت والوزن الصافي", "en": "Loss & Net Weight Test"},
    "Total Dépenses": {"fr": "Total Dépenses", "ar": "إجمالي المصاريف", "en": "Total Expenses"},
    "Du:": {"fr": "Du:", "ar": "من:", "en": "From:"},
    "Au:": {"fr": "Au:", "ar": "إلى:", "en": "To:"},
    "Filtrer par Période": {"fr": "Filtrer par Période", "ar": "تصفية حسب الفترة", "en": "Filter by Period"},
    "Historique des Sauvegardes Locales Disponibles:": {"fr": "Historique des Sauvegardes Locales Disponibles:", "ar": "سجل النسخ الاحتياطية المحلية المتاحة:", "en": "Available Local Backup History:"},
    "ex: CH-01": {"fr": "ex: CH-01", "ar": "مثال: CH-01", "en": "e.g. CH-01"},
    "ex: Chambre Pommes / Poires": {"fr": "ex: Chambre Pommes / Poires", "ar": "مثال: غرفة التفاح / الإجاص", "en": "e.g. Apple / Pear Chamber"},
    "Marchandises Déposées:": {"fr": "Marchandises Déposées:", "ar": "البضائع المودعة:", "en": "Stored Goods:"},
    "Lots en Stock à Décharger (Cochez les lots à sortir):": {"fr": "Lots en Stock à Décharger (Cochez les lots à sortir):", "ar": "الدفعات الموجودة في المخزون للإخراج (حدد الدفعات):", "en": "Lots in Stock to Unload (Select lots to remove):"},
    "Poids Brut: 0 kg": {"fr": "Poids Brut: 0 kg", "ar": "الوزن الإجمالي: 0 كغ", "en": "Gross Weight: 0 kg"},
    "Freinte: 0 kg": {"fr": "Freinte: 0 kg", "ar": "الفريت: 0 كغ", "en": "Loss: 0 kg"},
    "Poids Net: 0 kg": {"fr": "Poids Net: 0 kg", "ar": "الوزن الصافي: 0 كغ", "en": "Net Weight: 0 kg"},
    "Total Prestations: 0.00 DZD": {"fr": "Total Prestations: 0.00 DZD", "ar": "إجمالي الخدمات: 0.00 دج", "en": "Total Services: 0.00 DZD"},
    "Catégorie *:": {"fr": "Catégorie *:", "ar": "الفئة *:", "en": "Category *:"},
    "Montant *:": {"fr": "Montant *:", "ar": "المبلغ *:", "en": "Amount *:"},
    "Date Dépense:": {"fr": "Date Dépense:", "ar": "تاريخ المصروف:", "en": "Expense Date:"},
    "Motif / Description *:": {"fr": "Motif / Description *:", "ar": "السبب / الوصف *:", "en": "Reason / Description *:"},
    "Bénéficiaire:": {"fr": "Bénéficiaire:", "ar": "المستفيد:", "en": "Beneficiary:"},
    "Réf / N° Pièce:": {"fr": "Réf / N° Pièce:", "ar": "المرجع / رقم الوثيقة:", "en": "Ref. / Document No.:"},
    "TVA (%):": {"fr": "TVA (%):", "ar": "الضريبة (%):", "en": "VAT (%):"},
    "Lignes de Prestation / Facturation:": {"fr": "Lignes de Prestation / Facturation:", "ar": "بنود الخدمة / الفوترة:", "en": "Service / Billing Lines:"},
    "Imprimer Facture (PDF)": {"fr": "Imprimer Facture (PDF)", "ar": "طباعة الفاتورة (PDF)", "en": "Print Invoice (PDF)"},
    "Transmettez cet identifiant machine unique à votre fournisseur pour obtenir votre clé :": {"fr": "Transmettez cet identifiant machine unique à votre fournisseur pour obtenir votre clé :", "ar": "أرسل معرّف الجهاز الفريد إلى المزوّد للحصول على مفتاحك:", "en": "Send this unique machine identifier to your provider to obtain your key:"},
    "Édition:": {"fr": "Édition:", "ar": "الإصدار:", "en": "Edition:"},
    "Titulaire / Entreprise:": {"fr": "Titulaire / Entreprise:", "ar": "المالك / الشركة:", "en": "Holder / Company:"},
    "Durée restante:": {"fr": "Durée restante:", "ar": "المدة المتبقية:", "en": "Time Remaining:"},
    "Activer la Licence": {"fr": "Activer la Licence", "ar": "تفعيل الترخيص", "en": "Activate License"},
    "Client *:": {"fr": "Client *:", "ar": "الزبون *:", "en": "Customer *:"},
    "Facture à Imputer:": {"fr": "Facture à Imputer:", "ar": "الفاتورة المراد تحميل الدفعة عليها:", "en": "Invoice to Apply Payment To:"},
    "Montant Encaissé *:": {"fr": "Montant Encaissé *:", "ar": "المبلغ المحصل *:", "en": "Collected Amount *:"},
    "Date de Règlement:": {"fr": "Date de Règlement:", "ar": "تاريخ التسديد:", "en": "Payment Date:"},
    "Mode de Règlement:": {"fr": "Mode de Règlement:", "ar": "طريقة التسديد:", "en": "Payment Method:"},
    "Banque Émettrice:": {"fr": "Banque Émettrice:", "ar": "البنك المصدر:", "en": "Issuing Bank:"},
    "Non lié / Acompte libre": {"fr": "Non lié / Acompte libre", "ar": "غير مرتبط / تسبيق حر", "en": "Unlinked / Open Advance"},
    "Désignation Produit *:": {"fr": "Désignation Produit *:", "ar": "اسم المنتج *:", "en": "Product Name *:"},
    "Taux de Freinte par Défaut:": {"fr": "Taux de Freinte par Défaut:", "ar": "نسبة الفريت الافتراضية:", "en": "Default Loss Rate:"},
    "Tarif Unitaire par Défaut:": {"fr": "Tarif Unitaire par Défaut:", "ar": "السعر الوحدوي الافتراضي:", "en": "Default Unit Rate:"},
    "Unité de Tarification:": {"fr": "Unité de Tarification:", "ar": "وحدة التسعير:", "en": "Pricing Unit:"},
    "Température Idéale:": {"fr": "Température Idéale:", "ar": "درجة الحرارة المثالية:", "en": "Ideal Temperature:"},
    "Chambre Froide *:": {"fr": "Chambre Froide *:", "ar": "غرفة التبريد *:", "en": "Cold Chamber *:"},
    "Température Mesurée *:": {"fr": "Température Mesurée *:", "ar": "درجة الحرارة المقاسة *:", "en": "Measured Temperature *:"},
    "Hygrométrie (%):": {"fr": "Hygrométrie (%):", "ar": "الرطوبة (%):", "en": "Humidity (%):"},
    "Aucune chambre froide configurée.": {"fr": "Aucune chambre froide configurée.", "ar": "لم يتم إعداد أي غرفة تبريد.", "en": "No cold chamber configured."},
    "Règles Comptables & Légales Algériennes": {"fr": "Règles Comptables & Légales Algériennes", "ar": "القواعد المحاسبية والقانونية الجزائرية", "en": "Algerian Accounting & Legal Rules"},
    "Historique des Sauvegardes Locales Disponibles:": {"fr": "Historique des Sauvegardes Locales Disponibles:", "ar": "سجل النسخ الاحتياطية المحلية المتاحة:", "en": "Available Local Backup History:"},
    "Notes...": {"fr": "Notes...", "ar": "ملاحظات...", "en": "Notes..."},
    "Nom chauffeur - Matricule": {"fr": "Nom chauffeur - Matricule", "ar": "اسم السائق - رقم التسجيل", "en": "Driver name - Registration No."},
    "Valider le Bon d'Entrée": {"fr": "Valider le Bon d'Entrée", "ar": "تأكيد سند الدخول", "en": "Confirm Entry Slip"},
    "Notes / Remarques sur le déchargement...": {"fr": "Notes / Remarques sur le déchargement...", "ar": "ملاحظات حول التفريغ...", "en": "Unloading notes / remarks..."},
    "Lots en Stock à Décharger (Cochez les lots à sortir):": {"fr": "Lots en Stock à Décharger (Cochez les lots à sortir):", "ar": "الدفعات الموجودة في المخزون للإخراج (حدد الدفعات):", "en": "Lots in Stock to Unload (Select lots to remove):"},
    "Notes / Remarques...": {"fr": "Notes / Remarques...", "ar": "ملاحظات...", "en": "Notes / Remarks..."},
    "Bénéficiaire / Fournisseur": {"fr": "Bénéficiaire / Fournisseur", "ar": "المستفيد / المورّد", "en": "Beneficiary / Supplier"},
    "N° Facture / Reçu pièce comptable": {"fr": "N° Facture / Reçu pièce comptable", "ar": "رقم الفاتورة / وصل الوثيقة المحاسبية", "en": "Invoice No. / Accounting Receipt"},
    "ex: Facture Sonelgaz Électricité Février": {"fr": "ex: Facture Sonelgaz Électricité Février", "ar": "مثال: فاتورة كهرباء سونلغاز لشهر فبراير", "en": "e.g. Sonelgaz electricity bill for February"},
    "❄️ FRIGO MANAGER": {"fr": "❄️ FRIGO MANAGER", "ar": "❄️ فريغو ماناجر", "en": "❄️ FRIGO MANAGER"},
    "🟢 Licence Active": {"fr": "🟢 Licence Active", "ar": "🟢 الترخيص فعال", "en": "🟢 License Active"},
    "Client *:": {"fr": "Client *:", "ar": "الزبون *:", "en": "Customer *:"},
    "Facture à Imputer:": {"fr": "Facture à Imputer:", "ar": "الفاتورة المراد تحميل الدفعة عليها:", "en": "Invoice to Apply Payment To:"},
    "Montant Encaissé *:": {"fr": "Montant Encaissé *:", "ar": "المبلغ المحصل *:", "en": "Collected Amount *:"},
    "Date de Règlement:": {"fr": "Date de Règlement:", "ar": "تاريخ التسديد:", "en": "Payment Date:"},
    "Mode de Règlement:": {"fr": "Mode de Règlement:", "ar": "طريقة التسديد:", "en": "Payment Method:"},
    "Enregistrer": {"fr": "Enregistrer", "ar": "حفظ", "en": "Save"},
    "Validation": {"fr": "Validation", "ar": "تحقق", "en": "Validation"},
    "Le nom du client est obligatoire.": {"fr": "Le nom du client est obligatoire.", "ar": "اسم الزبون إجباري.", "en": "Customer name is required."},
    "Produit": {"ar": "المنتج", "en": "Product"},
    "Chambre Froide": {"ar": "غرفة التبريد", "en": "Cold Chamber"},
    "Poids Brut (kg)": {"ar": "الوزن الإجمالي (كغ)", "en": "Gross Weight (kg)"},
    "Nombre Caisses": {"ar": "عدد الصناديق", "en": "Box Count"},
    "Tarif (DZD)": {"ar": "التعرفة (دج)", "en": "Rate (DZD)"},
    "Aucune chambre froide configurée.": {"ar": "لم يتم إعداد أي غرفة تبريد.", "en": "No cold chamber configured."},
    "Vérification en cours...": {"ar": "جارٍ التحقق...", "en": "Verification in progress..."},
    "+ Autre Pays...": {"ar": "+ بلد آخر...", "en": "+ Other Country..."},
    "+ Enregistrer Dépense / تسجيل مصروف": {"ar": "+ تسجيل مصروف", "en": "+ Record Expense"},
    "+ Nouvelle Facture / فاتورة جديدة": {"ar": "+ فاتورة جديدة", "en": "+ New Invoice"},
    "Clients & Déposants": {"ar": "الزبائن والمودعون", "en": "Customers & Depositors"},
    "Code Devise (ISO 4217) *:": {"ar": "رمز العملة (ISO 4217) *:", "en": "Currency Code (ISO 4217) *:"},
    "Configuration multi-pays, paramètres fiscaux, mentions légales et comptes utilisateurs": {"ar": "إعدادات البلدان والضرائب والبيانات القانونية وحسابات المستخدمين", "en": "Multi-country, tax, legal and user account settings"},
    "Créances Clients à Recouvrer": {"ar": "ديون الزبائن المستحقة", "en": "Outstanding Customer Receivables"},
    "Date d'Expiration:": {"ar": "تاريخ الانتهاء:", "en": "Expiration Date:"},
    "Enregistrer tous les Paramètres": {"ar": "حفظ كل الإعدادات", "en": "Save All Settings"},
    "Factures Commerciales": {"ar": "الفواتير التجارية", "en": "Commercial Invoices"},
    "Format d'Affichage des Dates:": {"ar": "تنسيق عرض التواريخ:", "en": "Date Display Format:"},
    "Générer Bilan d'Exploitation (PDF)": {"ar": "إنشاء بيان الاستغلال (PDF)", "en": "Generate Operating Statement (PDF)"},
    "Imprimer Balances (PDF)": {"ar": "طباعة ميزان المراجعة (PDF)", "en": "Print Trial Balance (PDF)"},
    "Imprimer Bilan Comptable (PDF)": {"ar": "طباعة الميزانية المحاسبية (PDF)", "en": "Print Accounting Statement (PDF)"},
    "Modèle de Numérotation Factures:": {"ar": "نموذج ترقيم الفواتير:", "en": "Invoice Numbering Pattern:"},
    "Paiements espèces, chèques & reçus": {"ar": "الدفعات النقدية والشيكات والإيصالات", "en": "Cash payments, checks & receipts"},
    "Pays / Territoire *:": {"ar": "البلد / الإقليم *:", "en": "Country / Territory *:"},
    "Pays sélectionné: Algérie | Devise: DZD | Taux TVA: 19.0%": {"ar": "البلد المختار: الجزائر | العملة: DZD | معدل الضريبة: 19.0%", "en": "Selected country: Algeria | Currency: DZD | VAT rate: 19.0%"},
    "Produits & Tarifs": {"ar": "المنتجات والتعريفات", "en": "Products & Rates"},
    "Taux d'Occupation des Chambres Froides / حالة إشغال الغرف": {"ar": "معدل إشغال غرف التبريد", "en": "Cold Chamber Occupancy Rate"},
    "État des Chambres Froides en Temps Réel / حالة الغرف التبريدية": {"ar": "حالة غرف التبريد في الوقت الفعلي", "en": "Real-time Cold Chamber Status"},
    "Suivi des charges d'exploitation, électricité Sonelgaz, maintenance et fournitures": {"ar": "متابعة مصاريف الاستغلال والكهرباء والصيانة واللوازم", "en": "Tracking operating expenses, electricity, maintenance and supplies"},
    "Suivi des charges d'exploitation, électricité Sonelgaz, maintenance et fournitures": {"ar": "متابعة مصاريف الاستغلال والكهرباء والصيانة واللوازم", "en": "Tracking operating expenses, electricity, maintenance and supplies"},
    "Gestion du personnel, suivi des avances sur salaires et bulletins de versement": {"ar": "تسيير الموظفين ومتابعة التسبيقات وكشوفات دفع الرواتب", "en": "Employee management, salary advances and payment slips"},
    "Centre d'édition et d'exportation des états comptables, bilans et inventaires": {"ar": "مركز إعداد وتصدير الكشوف المحاسبية والميزانيات والجرد", "en": "Center for accounting statements, balance sheets and inventory exports"},
    "Stockage des marchandises, calcul automatique de la freinte et facturation": {"ar": "تخزين السلع والحساب الآلي للفريت وإصدار الفواتير", "en": "Goods storage, automatic loss calculation and billing"},
    "Traçabilité de la chaîne du froid, surveillance thermique continue et alertes": {"ar": "تتبع سلسلة التبريد والمراقبة الحرارية المستمرة والتنبيهات", "en": "Cold-chain traceability, continuous temperature monitoring and alerts"},
    "Entreprise d'Entreposage Frigorifique & Logistique": {"ar": "مؤسسة التخزين المبرد والخدمات اللوجستية", "en": "Cold Storage & Logistics Company"},
    "Indicateurs Clés d'Exploitation / مؤشرات الأداء الحقيقية": {"ar": "مؤشرات الأداء الرئيسية", "en": "Key Operating Indicators"},
    "Modules de Gestion & Navigation Rapide / وحدات التسيير والعمليات": {"ar": "وحدات التسيير والتنقل السريع", "en": "Management Modules & Quick Navigation"},
    "Tableau de Bord": {"ar": "لوحة القيادة", "en": "Dashboard"},
    "Vue analytique, KPIs & graphiques": {"ar": "عرض تحليلي ومؤشرات ورسوم بيانية", "en": "Analytics view, KPIs & charts"},
    "Clients & Déposants": {"ar": "الزبائن والمودعون", "en": "Customers & Depositors"},
    "Comptes, soldes & coordonnées": {"ar": "الحسابات والأرصدة وبيانات الاتصال", "en": "Accounts, balances & contact details"},
    "Tarification DZD/kg/jour, freinte": {"ar": "التسعير بالدينار/كغ/اليوم والفريت", "en": "DZD/kg/day pricing and loss"},
    "Gestion capacité & températures": {"ar": "إدارة السعة ودرجات الحرارة", "en": "Capacity & temperature management"},
    "Traçabilité des lots et palettes": {"ar": "تتبع الدفعات والمنصات", "en": "Batch and pallet traceability"},
    "Réception, pesage & enregistrement": {"ar": "الاستلام والوزن والتسجيل", "en": "Receiving, weighing & recording"},
    "Calcul séjour, freinte & frais DZD": {"ar": "حساب مدة التخزين والفريت والمصاريف بالدج", "en": "Storage duration, loss & DZD charges"},
    "Facturation TVA 19% & état des dettes": {"ar": "فوترة الضريبة 19٪ وحالة الديون", "en": "19% VAT invoicing & debt status"},
    "Encaissements": {"ar": "التحصيلات", "en": "Payments"},
    "Paiements espèces, chèques & reçus": {"ar": "الدفعات النقدية والشيكات والإيصالات", "en": "Cash payments, checks & receipts"},
    "Charges & Dépenses": {"ar": "المصاريف والتكاليف", "en": "Expenses & Charges"},
    "Électricité, entretien, consommables": {"ar": "الكهرباء والصيانة والمواد الاستهلاكية", "en": "Electricity, maintenance & supplies"},
    "Personnel & Paie": {"ar": "الموظفون والرواتب", "en": "Staff & Payroll"},
    "Employés, salaires et avances": {"ar": "الموظفون والرواتب والتسبيقات", "en": "Employees, salaries & advances"},
    "Suivi Températures": {"ar": "متابعة درجات الحرارة", "en": "Temperature Monitoring"},
    "Relevés quotidiens & conformité": {"ar": "القراءات اليومية والمطابقة", "en": "Daily readings & compliance"},
    "Rapports & Exports": {"ar": "التقارير والتصدير", "en": "Reports & Exports"},
    "Bilan comptable, PDF & Excel": {"ar": "البيان المحاسبي وPDF وExcel", "en": "Accounting statement, PDF & Excel"},
    "Sauvegardes Base": {"ar": "نسخ قاعدة البيانات الاحتياطية", "en": "Database Backups"},
    "Sécurité des données SQLite": {"ar": "أمان بيانات SQLite", "en": "SQLite data security"},
    "Paramètres Généraux": {"ar": "الإعدادات العامة", "en": "General Settings"},
    "Société, TVA, utilisateurs & rôles": {"ar": "الشركة والضريبة والمستخدمون والصلاحيات", "en": "Company, VAT, users & roles"},
    "Licence Logiciel": {"ar": "ترخيص البرنامج", "en": "Software License"},
    "Activation & clé d'enregistrement": {"ar": "التفعيل ومفتاح التسجيل", "en": "Activation & registration key"},
    "Taux d'Occupation des Chambres Froides / حالة إشغال الغرف": {"ar": "معدل إشغال غرف التبريد", "en": "Cold Chamber Occupancy Rate"},
    "Stock Total (kg)": {"ar": "إجمالي المخزون (كغ)", "en": "Total Stock (kg)"},
    "Lots Actifs": {"ar": "الدفعات النشطة", "en": "Active Batches"},
    "⚠️ AVERTISSEMENT FISCAL IMPORTANT :": {"ar": "⚠️ تنبيه ضريبي مهم:", "en": "⚠️ IMPORTANT TAX WARNING:"},
    "1. Pays d'Implantation & Configuration Régionale": {"ar": "1. بلد التأسيس والإعدادات الإقليمية", "en": "1. Country of Operation & Regional Configuration"},
    "2. Paramètres Monétaires & Symboles de Devise": {"ar": "2. الإعدادات النقدية ورموز العملة", "en": "2. Monetary Settings & Currency Symbols"},
    "3. Langue de l'Interface & Formats des Nombres et Dates": {"ar": "3. لغة الواجهة وتنسيقات الأرقام والتواريخ", "en": "3. Interface Language & Number/Date Formats"},
    "Configuration de la Taxe / TVA": {"ar": "إعداد الضريبة / TVA", "en": "Tax / VAT Configuration"},
    "Coordonnées Générales de l'Entreprise": {"ar": "المعلومات العامة للشركة", "en": "General Company Information"},
    "Identifiants Légaux & Fiscaux Officiels (Documents & Factures)": {"ar": "المعرفات القانونية والجبائية الرسمية (الوثائق والفواتير)", "en": "Official Legal & Tax IDs (Documents & Invoices)"},
    "Comptes Utilisateurs & Droits d'Accès:": {"ar": "حسابات المستخدمين وحقوق الوصول:", "en": "User Accounts & Access Rights:"},
    "Relevé de Température / تسجيل درجة الحرارة": {"ar": "تسجيل درجة الحرارة", "en": "Temperature Reading"},
    "Nouvel Utilisateur / مستخدم جديد": {"ar": "مستخدم جديد", "en": "New User"},
    "Date d'Entrée": {"ar": "تاريخ الدخول", "en": "Entry Date"},
    "Chambre": {"ar": "الغرفة", "en": "Chamber"},
    "Hygromètre (%)": {"ar": "الرطوبة (%)", "en": "Humidity (%)"},
    "Température (°C)": {"ar": "درجة الحرارة (°م)", "en": "Temperature (°C)"},
    "Date & Heure": {"ar": "التاريخ والوقت", "en": "Date & Time"},
    "Client": {"ar": "الزبون", "en": "Customer"},
    "Date": {"ar": "التاريخ", "en": "Date"},
    "Numéro de Reçu": {"ar": "رقم وصل القبض", "en": "Receipt Number"},
    "Facture Liée": {"ar": "الفاتورة المرتبطة", "en": "Related Invoice"},
    "N° Pièce / Réf": {"ar": "رقم الوثيقة / المرجع", "en": "Document No. / Ref."},
    "CASH": {"ar": "نقداً", "en": "Cash"},
    "Rôle:": {"fr": "Rôle:", "ar": "الدور:", "en": "Role:"},
    "Fiche Chambre Froide / بيانات غرفة التبريد": {"fr": "Fiche Chambre Froide", "ar": "بيانات غرفة التبريد", "en": "Cold Chamber Details"},
    "+ Nouvelle Chambre / غرفة جديدة": {"fr": "+ Nouvelle Chambre", "ar": "+ غرفة جديدة", "en": "+ New Chamber"},
    "Code / Identifiant *:": {"fr": "Code / Identifiant *:", "ar": "الرمز / المعرف *:", "en": "Code / Identifier *:"},
    "Désignation *:": {"fr": "Désignation *:", "ar": "التسمية *:", "en": "Name *:"},
    "Capacité Maximale *:": {"fr": "Capacité Maximale *:", "ar": "السعة القصوى *:", "en": "Maximum Capacity *:"},
    "Capacité Caisses:": {"fr": "Capacité Caisses:", "ar": "سعة الصناديق:", "en": "Box Capacity:"},
    "Température Min:": {"fr": "Température Min:", "ar": "الحد الأدنى للحرارة:", "en": "Minimum Temperature:"},
    "Température Max:": {"fr": "Température Max:", "ar": "الحد الأقصى للحرارة:", "en": "Maximum Temperature:"},
    "Statut Opérationnel:": {"fr": "Statut Opérationnel:", "ar": "الحالة التشغيلية:", "en": "Operational Status:"},
    "Plage Température": {"fr": "Plage Température", "ar": "نطاق درجة الحرارة", "en": "Temperature Range"},
    "Validation": {"fr": "Validation", "ar": "التحقق", "en": "Validation"},
    "Code et désignation obligatoires.": {"fr": "Code et désignation obligatoires.", "ar": "الرمز والتسمية إجباريان.", "en": "Code and name are required."},
    "Connecté:": {"fr": "Connecté:", "ar": "متصل:", "en": "Connected:"},
    "Intitulé de la Taxe (ex: TVA, VAT, ضريبة القيمة المضافة) *:": {"fr": "Intitulé de la Taxe (ex: TVA, VAT) *:", "ar": "اسم الضريبة (مثال: TVA أو VAT) *:", "en": "Tax Name (e.g. VAT) *:"},
    "Symbole en Arabe (ex: 10,000 د.ج):": {"fr": "Symbole en Arabe (ex: symbole local):", "ar": "رمز العملة بالعربية (مثال: 10,000 د.ج):", "en": "Arabic Currency Symbol (e.g. 10,000 DZD):"},
    "+ Nouveau Relevé / تسجيل قياس": {"fr": "+ Nouveau Relevé", "ar": "+ قراءة جديدة", "en": "+ New Reading"},
    "+ Enregistrer Dépense / تسجيل مصروف": {"fr": "+ Enregistrer Dépense", "ar": "+ تسجيل مصروف", "en": "+ Record Expense"},
    "+ Encaisser Règlement / قبض دفعة": {"fr": "+ Encaisser Règlement", "ar": "+ قبض دفعة", "en": "+ Receive Payment"},
    "+ Nouvelle Facture / فاتورة جديدة": {"fr": "+ Nouvelle Facture", "ar": "+ فاتورة جديدة", "en": "+ New Invoice"},
    "+ Nouveau Bon de Sortie / وصل خروج جديد": {"fr": "+ Nouveau Bon de Sortie", "ar": "+ سند خروج جديد", "en": "+ New Exit Slip"},
    "+ Nouveau Bon d'Entrée / وصل دخول جديد": {"fr": "+ Nouveau Bon d'Entrée", "ar": "+ سند دخول جديد", "en": "+ New Entry Slip"},
    "+ Nouveau Produit / سلعة جديدة": {"fr": "+ Nouveau Produit", "ar": "+ منتج جديد", "en": "+ New Product"},
    "+ Nouveau Client / زبون جديد": {"fr": "+ Nouveau Client", "ar": "+ زبون جديد", "en": "+ New Customer"},
    "Actualiser / تحديث": {"fr": "Actualiser", "ar": "تحديث", "en": "Refresh"},
    "Taux d'Occupation des Chambres Froides / حالة إشغال الغرف": {"fr": "Taux d'Occupation des Chambres Froides", "ar": "معدل إشغال غرف التبريد", "en": "Cold Chamber Occupancy Rate"},
    "Lots Récemment Stockés / الحصص المخزنة مؤخراً": {"fr": "Lots Récemment Stockés", "ar": "الدفعات المخزنة مؤخراً", "en": "Recently Stored Batches"},
    "Indicateurs Clés d'Exploitation / مؤشرات الأداء الحقيقية": {"fr": "Indicateurs Clés d'Exploitation", "ar": "مؤشرات الأداء الرئيسية", "en": "Key Operating Indicators"},
    "Modules de Gestion & Navigation Rapide / وحدات التسيير والعمليات": {"fr": "Modules de Gestion & Navigation Rapide", "ar": "وحدات التسيير والتنقل السريع", "en": "Management Modules & Quick Navigation"},
    "État des Chambres Froides en Temps Réel / حالة الغرف التبريدية": {"fr": "État des Chambres Froides en Temps Réel", "ar": "حالة غرف التبريد في الوقت الفعلي", "en": "Real-time Cold Chamber Status"},
    "Test Freinte & Poids Net": {"fr": "Test Freinte & Poids Net", "ar": "اختبار الفريت والوزن الصافي", "en": "Freinte & Net Weight Test"},
    "Vérification du poids brut, de la freinte et du poids net facturable": {"fr": "Vérification du poids brut, de la freinte et du poids net facturable", "ar": "التحقق من الوزن الإجمالي والفريت والوزن الصافي القابل للفوترة", "en": "Verify gross weight, freinte and billable net weight"},
    "Réinitialiser": {"fr": "Réinitialiser", "ar": "إعادة ضبط", "en": "Reset"},
    "Cette interface permet de vérifier la formule avant la facturation. La freinte reste optionnelle : 0 % signifie aucune déduction.": {"fr": "Cette interface permet de vérifier la formule avant la facturation. La freinte reste optionnelle : 0 % signifie aucune déduction.", "ar": "تسمح هذه الواجهة بالتحقق من المعادلة قبل الفوترة. الفريت اختيارية: نسبة 0٪ تعني عدم وجود أي خصم.", "en": "This screen verifies the formula before billing. Freinte is optional: 0% means no deduction."},
    "Appliquer la Freinte": {"fr": "Appliquer la Freinte", "ar": "تطبيق الفريت", "en": "Apply Freinte"},
    "Non renseigné": {"fr": "Non renseigné", "ar": "غير محدد", "en": "Not provided"},
    "Poids brut / total :": {"fr": "Poids brut / total :", "ar": "الوزن الإجمالي:", "en": "Gross / total weight:"},
    "Taux de Freinte :": {"fr": "Taux de Freinte :", "ar": "نسبة الفريت:", "en": "Freinte rate:"},
    "Poids réel à la sortie (facultatif) :": {"fr": "Poids réel à la sortie (facultatif) :", "ar": "الوزن الفعلي عند الخروج (اختياري):", "en": "Actual exit weight (optional):"},
    "Vérifier le calcul": {"fr": "Vérifier le calcul", "ar": "تحقق من الحساب", "en": "Verify Calculation"},
    "Poids brut:": {"fr": "Poids brut:", "ar": "الوزن الإجمالي:", "en": "Gross weight:"},
    "Freinte calculée:": {"fr": "Freinte calculée:", "ar": "الفريت المحسوبة:", "en": "Calculated freinte:"},
    "Poids net attendu:": {"fr": "Poids net attendu:", "ar": "الوزن الصافي المتوقع:", "en": "Expected net weight:"},
    "Poids réel sortie:": {"fr": "Poids réel sortie:", "ar": "الوزن الفعلي عند الخروج:", "en": "Actual exit weight:"},
    "Écart de contrôle:": {"fr": "Écart de contrôle:", "ar": "فرق التحقق:", "en": "Verification difference:"},
    "Statut:": {"fr": "Statut:", "ar": "الحالة:", "en": "Status:"},
    "CORRECT : le poids net correspond à la formule": {"fr": "CORRECT : le poids net correspond à la formule", "ar": "صحيح: الوزن الصافي مطابق للمعادلة", "en": "CORRECT: net weight matches the formula"},
    "ALERTE : le poids réel ne correspond pas au poids net attendu": {"fr": "ALERTE : le poids réel ne correspond pas au poids net attendu", "ar": "تنبيه: الوزن الفعلي لا يطابق الوزن الصافي المتوقع", "en": "ALERT: actual weight does not match expected net weight"},
    "Erreur": {"fr": "Erreur", "ar": "خطأ", "en": "Error"},
    "Fiche Salarié / بيانات الموظف": {"fr": "Fiche Salarié", "ar": "بيانات الموظف", "en": "Employee Details"},
    "Paiement Salaire / Avance": {"fr": "Paiement Salaire / Avance", "ar": "دفع الراتب / التسبيق", "en": "Salary / Advance Payment"},
    "+ Nouveau Salarié / موظف جديد": {"fr": "+ Nouveau Salarié", "ar": "+ موظف جديد", "en": "+ New Employee"},
    "Verser Salaire / Avance": {"fr": "Verser Salaire / Avance", "ar": "دفع راتب / تسبيق", "en": "Pay Salary / Advance"},
    "Prénom": {"fr": "Prénom", "ar": "الاسم", "en": "First name"},
    "Prénom *:": {"fr": "Prénom *:", "ar": "الاسم *:", "en": "First name *:"},
    "Nom": {"fr": "Nom", "ar": "اللقب", "en": "Last name"},
    "Nom *:": {"fr": "Nom *:", "ar": "اللقب *:", "en": "Last name *:"},
    "Poste / Fonction *:": {"fr": "Poste / Fonction *:", "ar": "المنصب / الوظيفة *:", "en": "Position / Role *:"},
    "Téléphone:": {"fr": "Téléphone:", "ar": "الهاتف:", "en": "Phone:"},
    "Salaire de Base:": {"fr": "Salaire de Base:", "ar": "الراتب الأساسي:", "en": "Base Salary:"},
    "Fréquence Paie:": {"fr": "Fréquence Paie:", "ar": "دورية الدفع:", "en": "Pay Frequency:"},
    "Notes:": {"fr": "Notes:", "ar": "ملاحظات:", "en": "Notes:"},
    "Type de Règlement:": {"fr": "Type de Règlement:", "ar": "نوع التسديد:", "en": "Payment Type:"},
    "Montant Versé *:": {"fr": "Montant Versé *:", "ar": "المبلغ المدفوع *:", "en": "Amount Paid *:"},
    "Date de Versement:": {"fr": "Date de Versement:", "ar": "تاريخ الدفع:", "en": "Payment Date:"},
    "Mode de Paiement:": {"fr": "Mode de Paiement:", "ar": "طريقة الدفع:", "en": "Payment Method:"},
    "Motif / Note:": {"fr": "Motif / Note:", "ar": "السبب / الملاحظة:", "en": "Reason / Note:"},
    "Nom et prénom obligatoires.": {"fr": "Nom et prénom obligatoires.", "ar": "الاسم واللقب إجباريان.", "en": "First and last name are required."},
    "Paiement Salaire Périodique": {"fr": "Paiement Salaire Périodique", "ar": "دفع الراتب الدوري", "en": "Periodic Salary Payment"},
    "Avance sur Salaire (Dette Ouvrier)": {"fr": "Avance sur Salaire (Dette Ouvrier)", "ar": "تسبيق على الراتب (دين العامل)", "en": "Salary Advance (Worker Debt)"},
    "ex: Salaire du mois en cours": {"fr": "ex: Salaire du mois en cours", "ar": "مثال: راتب الشهر الحالي", "en": "e.g. Current month salary"},
    "Magasinier Frigoriste": {"fr": "Magasinier Frigoriste", "ar": "أمين مخزن تبريد", "en": "Cold Storage Clerk"},
    "Opérateur Cariste": {"fr": "Opérateur Cariste", "ar": "سائق رافعة", "en": "Forklift Operator"},
    "Agent de Pesage": {"fr": "Agent de Pesage", "ar": "عامل الوزن", "en": "Weighing Clerk"},
    "Technicien Froid": {"fr": "Technicien Froid", "ar": "تقني تبريد", "en": "Refrigeration Technician"},
    "Gardien de Nuit": {"fr": "Gardien de Nuit", "ar": "حارس ليلي", "en": "Night Guard"},
    "Comptable / Facturier": {"fr": "Comptable / Facturier", "ar": "محاسب / مفوتر", "en": "Accountant / Invoicing Clerk"},
    "Responsable Logistique": {"fr": "Responsable Logistique", "ar": "مسؤول لوجستيك", "en": "Logistics Manager"},
    "Configuration des prestations d'entreposage, suivi des statuts d'encaissement et TVA": {"ar": "إعداد خدمات التخزين ومتابعة التحصيل والضريبة على القيمة المضافة", "en": "Storage service configuration, collection status and VAT tracking"},
    "Génère un tableur Excel complet contenant tous les lots, chambres, tonnages et durées.": {"ar": "إنشاء جدول Excel شامل يتضمن جميع الدفعات والغرف والأوزان والمدد.", "en": "Generate a complete Excel sheet with all lots, chambers, weights and durations."},
    "Édite le bilan analytique officiel avec total facturé, TVA, charges et bénéfice net.": {"ar": "إعداد البيان التحليلي الرسمي مع إجمالي الفواتير والضريبة والمصاريف والربح الصافي.", "en": "Prepare the official analytical statement with billed total, VAT, expenses and net profit."},
    "N° Dépense": {"ar": "رقم المصروف", "en": "Expense No."},
    "Catégorie": {"ar": "الفئة", "en": "Category"},
    "Description": {"ar": "الوصف", "en": "Description"},
    "Bénéficiaire": {"ar": "المستفيد", "en": "Beneficiary"},
    "Montant (DZD)": {"ar": "المبلغ (دج)", "en": "Amount (DZD)"},
    "Mode": {"ar": "طريقة الدفع", "en": "Method"},
    "N° Bon d'Entrée": {"ar": "رقم سند الدخول", "en": "Entry Slip No."},
    "N° Bon de Sortie": {"ar": "رقم سند الخروج", "en": "Exit Slip No."},
    "Date": {"ar": "التاريخ", "en": "Date"},
    "Client / Déposant": {"ar": "الزبون / المودع", "en": "Customer / Depositor"},
    "Poids Total (kg)": {"ar": "الوزن الإجمالي (كغ)", "en": "Total Weight (kg)"},
    "Total Caisses": {"ar": "إجمالي الصناديق", "en": "Total Boxes"},
    "Matricule / Chauffeur": {"ar": "رقم المركبة / السائق", "en": "Plate / Driver"},
    "ID": {"ar": "المعرف", "en": "ID"},
    "Nom & Prénom": {"ar": "الاسم واللقب", "en": "Full Name"},
    "Poste / Fonction": {"ar": "المنصب / الوظيفة", "en": "Position"},
    "Salaire Base (DZD)": {"ar": "الراتب الأساسي (دج)", "en": "Base Salary (DZD)"},
    "Avances en Cours (DZD)": {"ar": "التسبيقات الحالية (دج)", "en": "Current Advances (DZD)"},
    "Fréquence": {"ar": "التواتر", "en": "Frequency"},
    "Téléphone": {"ar": "الهاتف", "en": "Phone"},
    "Actif": {"ar": "نشط", "en": "Active"},
    "Opérateur": {"ar": "المشغّل", "en": "Operator"},
    "Empreinte SHA-256": {"ar": "بصمة SHA-256", "en": "SHA-256 Hash"},
    "Nom du Fichier": {"ar": "اسم الملف", "en": "File Name"},
    "Taille": {"ar": "الحجم", "en": "Size"},
    "Date & Heure": {"ar": "التاريخ والوقت", "en": "Date & Time"},
    "Poids Restant (kg)": {"ar": "الوزن المتبقي (كغ)", "en": "Remaining Weight (kg)"},
    "Caisses": {"ar": "الصناديق", "en": "Boxes"},
    "Fiche Client / بيانات الزبون": {"ar": "بيانات الزبون", "en": "Customer Details"},
    "Fiche Chambre Froide / بيانات غرفة التبريد": {"ar": "بيانات غرفة التبريد", "en": "Cold Chamber Details"},
    "Fiche Produit / بيانات السلعة": {"ar": "بيانات السلعة", "en": "Product Details"},
    "Fiche Salarié / بيانات الموظف": {"ar": "بيانات الموظف", "en": "Employee Details"},
    "Nouveau Bon d'Entrée / وصل دخول جديد": {"ar": "وصل دخول جديد", "en": "New Entry Slip"},
    "Nouveau Bon de Sortie / وصل خروج جديد": {"ar": "وصل خروج جديد", "en": "New Exit Slip"},
    "Nouvelle Dépense / تسجيل مصروف": {"ar": "تسجيل مصروف جديد", "en": "New Expense"},
    "Nouvelle Facture Commerciale / فاتورة جديدة": {"ar": "فاتورة تجارية جديدة", "en": "New Commercial Invoice"},
    "Encaissement Règlement / تسجيل دفعة جديدة": {"ar": "تسجيل دفعة جديدة", "en": "New Payment"},
    "Relevé de Température / تسجيل درجة الحرارة": {"ar": "تسجيل درجة الحرارة", "en": "Temperature Reading"},
    "Ajouter un Nouveau Pays / Add Country": {"ar": "إضافة بلد جديد", "en": "Add New Country"},
    "Nouvel Utilisateur / مستخدم جديد": {"ar": "مستخدم جديد", "en": "New User"},
    "Date d'Entrée:": {"ar": "تاريخ الدخول:", "en": "Entry Date:"},
    "Date d'Émission:": {"ar": "تاريخ الإصدار:", "en": "Issue Date:"},
    "TVA (%)": {"ar": "الضريبة على القيمة المضافة (%)", "en": "VAT (%)"},
    "Poids Brut:": {"ar": "الوزن الإجمالي:", "en": "Gross Weight:"},
    "Freinte:": {"ar": "الفريت:", "en": "Loss:"},
    "Poids Net:": {"ar": "الوزن الصافي:", "en": "Net Weight:"},
    "Total Prestations:": {"ar": "إجمالي الخدمات:", "en": "Total Services:"},
    "Sortir": {"ar": "إخراج", "en": "Release"},
    "✓ Sélectionné": {"ar": "✓ محدد", "en": "✓ Selected"},
    "Lots en Stock à Décharger (Cochez les lots à sortir):": {"ar": "الدفعات المخزنة للإخراج (حدد الدفعات المراد إخراجها):", "en": "Lots in storage to release (check the lots to release):"},
    "Marchandises Déposées:": {"ar": "السلع المودعة:", "en": "Deposited Goods:"},
    "Lignes de Prestation / Facturation:": {"ar": "بنود الخدمة / الفوترة:", "en": "Service / Billing Lines:"},
    "1. Inventaire & Stocks Physiques": {"ar": "1. الجرد والمخزونات الفعلية", "en": "1. Physical Inventory & Stock"},
    "Exporter Inventaire Général (Excel .xlsx)": {"ar": "تصدير الجرد العام (Excel .xlsx)", "en": "Export General Inventory (Excel .xlsx)"},
    "2. Bilan Financier & Chiffre d'Affaires": {"ar": "2. التقرير المالي ورقم الأعمال", "en": "2. Financial Statement & Revenue"},
    "1. Identifiant Machine Unique (Empreinte Matérielle)": {"ar": "1. معرف الجهاز الفريد (البصمة المادية)", "en": "1. Unique Machine ID (Hardware Fingerprint)"},
    "2. État Actuel de la Licence Logicielle": {"ar": "2. الحالة الحالية لترخيص البرنامج", "en": "2. Current Software License Status"},
    "3. Activer une Nouvelle Clé de Licence": {"ar": "3. تفعيل مفتاح ترخيص جديد", "en": "3. Activate a New License Key"},
    "Copier Empreinte": {"ar": "نسخ البصمة", "en": "Copy Fingerprint"},
    "✓ LICENCE OFFICIELLE ACTIVE": {"ar": "✓ الترخيص الرسمي مفعّل", "en": "✓ OFFICIAL LICENSE ACTIVE"},
    "⚠ LICENCE INACTIVE": {"ar": "⚠ الترخيص غير مفعّل", "en": "⚠ LICENSE INACTIVE"},
    "Activation requise": {"ar": "التفعيل مطلوب", "en": "Activation Required"},
    "Non enregistré": {"ar": "غير مسجل", "en": "Not Registered"},
    "Illimitée": {"ar": "غير محدودة", "en": "Unlimited"},
    "Rechercher lot, client ou produit...": {"ar": "ابحث عن دفعة أو زبون أو منتج...", "en": "Search lot, customer or product..."},
    "Rechercher par nom, téléphone, entreprise, NIF...": {"ar": "البحث بالاسم أو الهاتف أو الشركة أو الرقم الجبائي...", "en": "Search by name, phone, company or tax ID..."},
    "Enregistrer le Pays": {"ar": "حفظ البلد", "en": "Save Country"},
    "Identifiant de connexion": {"ar": "معرف الدخول", "en": "Login ID"},
    "Nom et prénom": {"ar": "الاسم واللقب", "en": "First and Last Name"},
    "Nouveau mot de passe (min 8 car.)": {"ar": "كلمة مرور جديدة (8 أحرف على الأقل)", "en": "New password (min. 8 characters)"},
    "Confirmer le mot de passe": {"ar": "تأكيد كلمة المرور", "en": "Confirm password"},
    "Configuration de la Taxe / TVA": {"ar": "إعداد الضريبة / TVA", "en": "Tax / VAT Configuration"},
    "Coordonnées Générales de l'Entreprise": {"ar": "المعلومات العامة للشركة", "en": "General Company Information"},
    "Identifiants Légaux & Fiscaux Officiels (Documents & Factures)": {"ar": "المعرفات القانونية والجبائية الرسمية (الوثائق والفواتير)", "en": "Official Legal & Tax IDs (Documents & Invoices)"},
    "+ Nouvel Utilisateur": {"ar": "+ مستخدم جديد", "en": "+ New User"},
    "Marchandises Déposées:": {"fr": "Marchandises Déposées:", "ar": "السلع المودعة:", "en": "Deposited Goods:"},
    "+ Ajouter Ligne": {"fr": "+ Ajouter Ligne", "ar": "+ إضافة سطر", "en": "+ Add Line"},
    "Notes / Modalités de règlement...": {"fr": "Notes / Modalités de règlement...", "ar": "ملاحظات / شروط التسديد...", "en": "Notes / Payment terms..."},
    "Collez le bloc cryptographique complet de votre clé de licence ci-dessous :": {"fr": "Collez le bloc cryptographique complet de votre clé de licence ci-dessous :", "ar": "ألصق كتلة التشفير الكاملة لمفتاح الترخيص أدناه:", "en": "Paste the complete cryptographic block of your license key below:"},
    "Frigo Manager - Connexion / تسجيل الدخول": {"fr": "Frigo Manager - Connexion", "ar": "Frigo Manager - تسجيل الدخول", "en": "Frigo Manager - Login"},
    "Initialisation du Système / تهيئة النظام": {"fr": "Initialisation du Système", "ar": "تهيئة النظام", "en": "System Setup"},
    "Pays d'Implantation *:": {"fr": "Pays d'Implantation *:", "ar": "بلد النشاط *:", "en": "Operating Country *:"},
    "Veuillez renseigner l'identifiant et le mot de passe.": {"fr": "Veuillez renseigner l'identifiant et le mot de passe.", "ar": "يرجى إدخال اسم المستخدم وكلمة المرور.", "en": "Please enter the username and password."},
    "N° Pièce / Référence:": {"fr": "N° Pièce / Référence:", "ar": "رقم الوثيقة / المرجع:", "en": "Document No. / Reference:"},
    "Catégorie:": {"fr": "Catégorie:", "ar": "الفئة:", "en": "Category:"},
    "Taux de TVA indicatif:": {"fr": "Taux de TVA indicatif:", "ar": "نسبة الضريبة الاسترشادية:", "en": "Indicative VAT rate:"},
    "Intitulé Taxe:": {"fr": "Intitulé Taxe:", "ar": "اسم الضريبة:", "en": "Tax name:"},
    "Identifiant *:": {"fr": "Identifiant *:", "ar": "المعرّف *:", "en": "Username *:"},
    "Mot de Passe *:": {"fr": "Mot de Passe *:", "ar": "كلمة المرور *:", "en": "Password *:"},
    "Nom Complet *:": {"fr": "Nom Complet *:", "ar": "الاسم الكامل *:", "en": "Full Name *:"},
    "Rôle / Permissions:": {"fr": "Rôle / Permissions:", "ar": "الدور / الصلاحيات:", "en": "Role / Permissions:"},
    "Nouveau Mot de Passe:": {"fr": "Nouveau Mot de Passe:", "ar": "كلمة المرور الجديدة:", "en": "New Password:"},
    "Confirmation:": {"fr": "Confirmation:", "ar": "التأكيد:", "en": "Confirmation:"},
    "Langue Active du Système *:": {"fr": "Langue Active du Système *:", "ar": "لغة النظام النشطة *:", "en": "Active System Language *:"},
    "Séparateur Décimal:": {"fr": "Séparateur Décimal:", "ar": "الفاصل العشري:", "en": "Decimal Separator:"},
    "Séparateur des Milliers:": {"fr": "Séparateur des Milliers:", "ar": "فاصل الآلاف:", "en": "Thousands Separator:"},
    "Taux de Freinte par Défaut (Perte de Poids):": {"fr": "Taux de Freinte par Défaut (Perte de Poids):", "ar": "نسبة الفريت الافتراضية (فقدان الوزن):", "en": "Default Freinte Rate (Weight Loss):"},
    "Raison Sociale / Nom Entreprise *:": {"fr": "Raison Sociale / Nom Entreprise *:", "ar": "الاسم التجاري / اسم الشركة *:", "en": "Business / Company Name *:"},
    "Adresse des Entrepôts / Siège:": {"fr": "Adresse des Entrepôts / Siège:", "ar": "عنوان المستودعات / المقر:", "en": "Warehouse / Head Office Address:"},
    "Comptes Utilisateurs & Droits d'Accès:": {"fr": "Comptes Utilisateurs & Droits d'Accès:", "ar": "حسابات المستخدمين وصلاحيات الوصول:", "en": "User Accounts & Access Rights:"},
    "Historique des Sauvegardes Locales Disponibles:": {"fr": "Historique des Sauvegardes Locales Disponibles:", "ar": "سجل النسخ الاحتياطية المحلية المتاحة:", "en": "Available Local Backup History:"},
    "Lots en Stock à Décharger (Cochez les lots à sortir):": {"fr": "Lots en Stock à Décharger (Cochez les lots à sortir):", "ar": "الدفعات الموجودة في المخزون للإخراج (حدد الدفعات):", "en": "Lots in Stock to Unload (Select lots to remove):"},
    "Lignes de Prestation / Facturation:": {"fr": "Lignes de Prestation / Facturation:", "ar": "بنود الخدمة / الفوترة:", "en": "Service / Billing Lines:"},
    "Les taux de TVA et taxes ci-dessous sont renseignés à titre purement indicatif. Selon la législation fiscale de votre pays, votre régime (réel, agricole, exonération d'entrepôt frigorifique) et la loi de finances en vigueur, vous devez obligatoirement vérifier et ajuster ce taux avec votre comptable agréé.": {"fr": "Les taux de TVA et taxes ci-dessous sont renseignés à titre purement indicatif. Selon la législation fiscale de votre pays, votre régime (réel, agricole, exonération d'entrepôt frigorifique) et la loi de finances en vigueur, vous devez obligatoirement vérifier et ajuster ce taux avec votre comptable agréé.", "ar": "نسب الضريبة والرسوم أدناه استرشادية فقط. يجب التحقق منها وتعديلها مع محاسب معتمد وفق تشريعات بلدك ونظامك الجبائي وقانون المالية الساري.", "en": "The VAT and tax rates below are indicative only. Verify and adjust them with a certified accountant according to your country's tax law, tax regime and current finance law."},
    "ex: DZD, MAD, FCFA, SAR": {"fr": "ex: DZD, MAD, FCFA, SAR", "ar": "مثال: DZD، MAD، FCFA، SAR", "en": "e.g. DZD, MAD, XOF, SAR"},
    "N° Chèque / Virement / Bordereau": {"fr": "N° Chèque / Virement / Bordereau", "ar": "رقم الشيك / التحويل / السند", "en": "Check / Transfer / Slip No."},
    "Remarques éventuelles...": {"fr": "Remarques éventuelles...", "ar": "ملاحظات إضافية...", "en": "Additional remarks..."},
    "Toutes les Chambres": {"fr": "Toutes les Chambres", "ar": "كل الغرف", "en": "All Chambers"},
    "PER_KG_DAY": {"fr": "PER_KG_DAY", "ar": "لكل كغ / يوم", "en": "PER_KG_DAY"},
    "Par Kg / Jour (PER_KG_DAY)": {"fr": "Par Kg / Jour (PER_KG_DAY)", "ar": "لكل كغ / يوم", "en": "Per Kg / Day (PER_KG_DAY)"},
    "PER_BOX_DAY": {"fr": "PER_BOX_DAY", "ar": "لكل صندوق / يوم", "en": "PER_BOX_DAY"},
    "Par Caisse / Jour (PER_BOX_DAY)": {"fr": "Par Caisse / Jour (PER_BOX_DAY)", "ar": "لكل صندوق / يوم", "en": "Per Box / Day (PER_BOX_DAY)"},
    "PER_KG_MONTH": {"fr": "PER_KG_MONTH", "ar": "لكل كغ / شهر", "en": "PER_KG_MONTH"},
    "Par Kg / Mois (PER_KG_MONTH)": {"fr": "Par Kg / Mois (PER_KG_MONTH)", "ar": "لكل كغ / شهر", "en": "Per Kg / Month (PER_KG_MONTH)"},
    "PER_BOX_MONTH": {"fr": "PER_BOX_MONTH", "ar": "لكل صندوق / شهر", "en": "PER_BOX_MONTH"},
    "Par Caisse / Mois (PER_BOX_MONTH)": {"fr": "Par Caisse / Mois (PER_BOX_MONTH)", "ar": "لكل صندوق / شهر", "en": "Per Box / Month (PER_BOX_MONTH)"},
    "FLAT_KG": {"fr": "FLAT_KG", "ar": "سعر ثابت لكل كغ", "en": "FLAT_KG"},
    "Forfait Fixe par Kg (FLAT_KG)": {"fr": "Forfait Fixe par Kg (FLAT_KG)", "ar": "سعر جزافي لكل كغ", "en": "Fixed Rate per Kg (FLAT_KG)"},
    "FLAT_BOX": {"fr": "FLAT_BOX", "ar": "سعر ثابت لكل صندوق", "en": "FLAT_BOX"},
    "Forfait Fixe par Caisse (FLAT_BOX)": {"fr": "Forfait Fixe par Caisse (FLAT_BOX)", "ar": "سعر جزافي لكل صندوق", "en": "Fixed Rate per Box (FLAT_BOX)"},
    "Code ISO (2 lettres) *:": {"fr": "Code ISO (2 lettres) *:", "ar": "رمز ISO (حرفان) *:", "en": "ISO Code (2 letters) *:"},
    "Nom en Français *:": {"fr": "Nom en Français *:", "ar": "الاسم بالفرنسية *:", "en": "French Name *:"},
    "Nom en Arabe:": {"fr": "Nom en Arabe:", "ar": "الاسم بالعربية:", "en": "Arabic Name:"},
    "Nom en Anglais:": {"fr": "Nom en Anglais:", "ar": "الاسم بالإنجليزية:", "en": "English Name:"},
    "Code Devise (ISO) *:": {"fr": "Code Devise (ISO) *:", "ar": "رمز العملة (ISO) *:", "en": "Currency Code (ISO) *:"},
    "Symbole Monétaire (FR) *:": {"fr": "Symbole Monétaire (FR) *:", "ar": "رمز العملة (بالفرنسية) *:", "en": "Currency Symbol (FR) *:"},
    "Symbole Monétaire (AR):": {"fr": "Symbole Monétaire (AR):", "ar": "رمز العملة (بالعربية):", "en": "Currency Symbol (AR):"},
    "Symbole en Français (ex: 10 000 DA) *:": {"fr": "Symbole en Français (ex: 10 000 DA) *:", "ar": "الرمز بالفرنسية (مثال: 10 000 DA) *:", "en": "French Symbol (e.g. 10,000 DZD) *:"},
    "Symbole en Anglais (ex: 10,000 DZD):": {"fr": "Symbole en Anglais (ex: 10,000 DZD):", "ar": "الرمز بالإنجليزية (مثال: 10,000 DZD):", "en": "English Symbol (e.g. 10,000 DZD):"},
    "ex: admin": {"fr": "ex: admin", "ar": "مثال: admin", "en": "e.g. admin"},
    "ex: Mohammed Benali": {"fr": "ex: Mohammed Benali", "ar": "مثال: محمد بن علي", "en": "e.g. Mohammed Benali"},
    "Min. 8 caractères": {"fr": "Min. 8 caractères", "ar": "8 أحرف على الأقل", "en": "Min. 8 characters"},
    "SARL FRIGO LOGISTIQUE": {"fr": "SARL FRIGO LOGISTIQUE", "ar": "شركة فريغو للخدمات اللوجستية", "en": "FRIGO LOGISTICS LLC"},
    "ex: BNA, CPA, BEA, CCP...": {"fr": "ex: BNA, CPA, BEA, CCP...", "ar": "مثال: BNA، CPA، BEA، CCP...", "en": "e.g. BNA, CPA, BEA, CCP..."},
    "ex: Pommes Golden, Dattes Deglet Nour, Viande Congelée": {"fr": "ex: Pommes Golden, Dattes Deglet Nour, Viande Congelée", "ar": "مثال: تفاح غولدن، تمر دقلة نور، لحم مجمد", "en": "e.g. Golden Apples, Deglet Nour Dates, Frozen Meat"},
    "ex: TN, QA, AE, ML, etc. (2 lettres)": {"fr": "ex: TN, QA, AE, ML, etc. (2 lettres)", "ar": "مثال: TN، QA، AE، ML، إلخ (حرفان)", "en": "e.g. TN, QA, AE, ML, etc. (2 letters)"},
    "ex: Mali": {"fr": "ex: Mali", "ar": "مثال: مالي", "en": "e.g. Mali"},
    "ex: مالي": {"fr": "ex: مالي", "ar": "مثال: مالي", "en": "e.g. Mali"},
    "ex: XOF, USD, QAR": {"fr": "ex: XOF, USD, QAR", "ar": "مثال: XOF، USD، QAR", "en": "e.g. XOF, USD, QAR"},
    "ex: FCFA, $, QAR": {"fr": "ex: FCFA, $, QAR", "ar": "مثال: FCFA، $، QAR", "en": "e.g. XOF, $, QAR"},
    "ex: ف.سيا, ر.ق": {"fr": "ex: ف.سيا, ر.ق", "ar": "مثال: ف.سيا، ر.ق", "en": "e.g. XOF, QAR"},
    "ex: DZD, MAD, XOF, EGP, SAR": {"fr": "ex: DZD, MAD, XOF, EGP, SAR", "ar": "مثال: DZD، MAD، XOF، EGP، SAR", "en": "e.g. DZD, MAD, XOF, EGP, SAR"},
    "ex: DA, DH, FCFA, MRU, EGP, SAR": {"fr": "ex: DA, DH, FCFA, MRU, EGP, SAR", "ar": "مثال: دج، درهم، FCFA، MRU، EGP، SAR", "en": "e.g. DZD, MAD, XOF, MRU, EGP, SAR"},
    "ex: د.ج, د.م., ف.سيا, ج.م, ر.س": {"fr": "ex: د.ج, د.م., ف.سيا, ج.م, ر.س", "ar": "مثال: د.ج، د.م، ف.سيا، ج.م، ر.س", "en": "e.g. DZD, MAD, XOF, EGP, SAR"},
    "ex: FACT-DZ-{YEAR}- ou FGP-{YEAR}-": {"fr": "ex: FACT-DZ-{YEAR}- ou FGP-{YEAR}-", "ar": "مثال: FACT-DZ-{YEAR}- أو FGP-{YEAR}-", "en": "e.g. FACT-DZ-{YEAR}- or FGP-{YEAR}-"},
    "Mot de passe": {"fr": "Mot de passe", "ar": "كلمة المرور", "en": "Password"},
    "TVA": {"fr": "TVA", "ar": "الضريبة على القيمة المضافة", "en": "VAT"},
    "Taux de TVA / Taxe Applicable *:": {"fr": "Taux de TVA / Taxe Applicable *:", "ar": "نسبة الضريبة المطبقة *:", "en": "Applicable VAT / Tax Rate *:"},
    "Ce taux a été vérifié et validé conformément aux lois fiscales locales": {"fr": "Ce taux a été vérifié et validé conformément aux lois fiscales locales", "ar": "تم التحقق من هذه النسبة واعتمادها وفق القوانين الجبائية المحلية", "en": "This rate has been verified and approved under local tax laws"},
    "QLabel": {"fr": "QLabel", "ar": "QLabel", "en": "QLabel"},
    "• Le Total Facturé (TTC) correspond à la somme des factures émises, TVA comprise.\n• Les encaissements représentent les règlements réels perçus (Espèces, Chèques, Virements).\n• Le résultat net de trésorerie est calculé selon la formule : (Encaissements Réels - Charges d'Exploitation - Salaires Payés).\n• Les montants et devises sont conformes à la réglementation du Dinar Algérien (DZD).": {"fr": "• Le Total Facturé (TTC) correspond à la somme des factures émises, TVA comprise.\n• Les encaissements représentent les règlements réels perçus (Espèces, Chèques, Virements).\n• Le résultat net de trésorerie est calculé selon la formule : (Encaissements Réels - Charges d'Exploitation - Salaires Payés).\n• Les montants et devises sont conformes à la réglementation du Dinar Algérien (DZD).", "ar": "• إجمالي الفوترة شامل الرسم هو مجموع الفواتير الصادرة مع الضريبة.\n• التحصيلات هي المبالغ المسددة فعلياً (نقداً، شيكات، تحويلات).\n• صافي نتيجة الخزينة يحسب وفق المعادلة: (التحصيلات الفعلية - مصاريف التشغيل - الرواتب المدفوعة).\n• المبالغ والعملات مطابقة لنظام الدينار الجزائري (دج).", "en": "• Total billed including VAT is the sum of issued invoices.\n• Collections are the payments actually received (cash, checks, transfers).\n• Cash-basis net result is calculated as: (Actual Collections - Operating Expenses - Salaries Paid).\n• Amounts and currencies follow the Algerian Dinar (DZD) configuration."},
}



# Additional legacy UI literals hardened during V13 audit.
_LITERAL_OVERRIDES.update({
    "Fiche Produit / بيانات السلعة": {"fr": "Fiche Produit", "ar": "بيانات السلعة", "en": "Product Details"},
    "ex: Pommes Golden, Dattes Deglet Nour, Viande Congelée": {"fr": "ex: Pommes Golden, Dattes Deglet Nour, Viande Congelée", "ar": "مثال: تفاح غولدن، تمر دقلة نور، لحم مجمد", "en": "e.g. Golden Apples, Deglet Nour Dates, Frozen Meat"},
    "Désignation Produit *:": {"fr": "Désignation Produit *:", "ar": "اسم المنتج *:", "en": "Product Name *:"},
    "Catégorie:": {"fr": "Catégorie:", "ar": "الفئة:", "en": "Category:"},
    "Taux de Freinte par Défaut:": {"fr": "Taux de Freinte par Défaut:", "ar": "نسبة الفريت الافتراضية:", "en": "Default Loss Rate:"},
    "Tarif Unitaire par Défaut:": {"fr": "Tarif Unitaire par Défaut:", "ar": "التعريفة الوحدوية الافتراضية:", "en": "Default Unit Rate:"},
    "Unité de Tarification:": {"fr": "Unité de Tarification:", "ar": "وحدة التسعير:", "en": "Pricing Unit:"},
    "Température Idéale:": {"fr": "Température Idéale:", "ar": "درجة الحرارة المثالية:", "en": "Ideal Temperature:"},
    "La désignation du produit est obligatoire.": {"fr": "La désignation du produit est obligatoire.", "ar": "اسم المنتج إجباري.", "en": "Product name is required."},
    "Le nom du client est obligatoire.": {"fr": "Le nom du client est obligatoire.", "ar": "اسم الزبون إجباري.", "en": "Customer name is required."},
    "Nouvelle Facture Commerciale / فاتورة جديدة": {"fr": "Nouvelle Facture Commerciale", "ar": "فاتورة تجارية جديدة", "en": "New Commercial Invoice"},
    "Client / Raison Sociale *:": {"fr": "Client / Raison Sociale *:", "ar": "الزبون / الاسم التجاري *:", "en": "Customer / Business Name *:"},
    "Date d'Émission:": {"fr": "Date d'Émission:", "ar": "تاريخ الإصدار:", "en": "Issue Date:"},
    "Lignes de Prestation / Facturation:": {"fr": "Lignes de Prestation / Facturation:", "ar": "بنود الخدمة / الفوترة:", "en": "Service / Billing Lines:"},
    "+ Ajouter Ligne": {"fr": "+ Ajouter Ligne", "ar": "+ إضافة سطر", "en": "+ Add Line"},
    "Veuillez coller votre clé de licence.": {"fr": "Veuillez coller votre clé de licence.", "ar": "يرجى لصق مفتاح الترخيص.", "en": "Please paste your license key."},
    "Licence Validée": {"fr": "Licence Validée", "ar": "تم التحقق من الترخيص", "en": "License Validated"},
    "Erreur d'Activation": {"fr": "Erreur d'Activation", "ar": "خطأ في التفعيل", "en": "Activation Error"},
    "Félicitations ! Votre licence Frigo Gestion Pro ({edition}) est désormais activée pour {company}.": {"fr": "Félicitations ! Votre licence Frigo Gestion Pro ({edition}) est désormais activée pour {company}.", "ar": "تهانينا! تم تفعيل ترخيص Frigo Gestion Pro ({edition}) للشركة {company}.", "en": "Congratulations! Your Frigo Gestion Pro license ({edition}) is now active for {company}."},

    "ID": {"fr": "ID", "ar": "المعرّف", "en": "ID"},
    "Désignation": {"fr": "Désignation", "ar": "التسمية", "en": "Product Name"},
    "Catégorie": {"fr": "Catégorie", "ar": "الفئة", "en": "Category"},
    "Freinte Défaut": {"fr": "Freinte Défaut", "ar": "الفريت الافتراضي", "en": "Default Loss"},
    "Tarif Standard": {"fr": "Tarif Standard", "ar": "التعرفة القياسية", "en": "Standard Rate"},
    "Unité Facturation": {"fr": "Unité Facturation", "ar": "وحدة الفوترة", "en": "Billing Unit"},
    "Erreur": {"fr": "Erreur", "ar": "خطأ", "en": "Error"},
    "Confirmation": {"fr": "Confirmation", "ar": "تأكيد", "en": "Confirmation"},
    "Succès": {"fr": "Succès", "ar": "نجاح", "en": "Success"},
    "Catalogue des denrées et produits frigorifiés, barème des prix et taux de freinte": {"fr": "Catalogue des denrées et produits frigorifiés, barème des prix et taux de freinte", "ar": "دليل المواد والمنتجات المبردة والمجمدة، الأسعار ونسب الفريت", "en": "Catalog of refrigerated and frozen goods, standard rates and loss percentages"},
    "+ Nouveau Produit / سلعة جديدة": {"fr": "+ Nouveau Produit", "ar": "+ سلعة جديدة", "en": "+ New Product"},
    "Génère un tableur Excel complet contenant tous les lots, chambres, tonnages et durées.": {"fr": "Génère un tableur Excel complet contenant tous les lots, chambres, tonnages et durées.", "ar": "إنشاء ملف Excel شامل للدفعات والغرف والأوزان ومدد التخزين.", "en": "Generates a complete Excel workbook with lots, chambers, weights and storage durations."},
    "1. Inventaire & Stocks Physiques": {"fr": "1. Inventaire & Stocks Physiques", "ar": "1. الجرد والمخزون الفعلي", "en": "1. Inventory & Physical Stock"},
    "2. Bilan Financier & Chiffre d'Affaires": {"fr": "2. Bilan Financier & Chiffre d'Affaires", "ar": "2. البيان المالي ورقم الأعمال", "en": "2. Financial Statement & Revenue"},
    "Exporter Inventaire Général (Excel .xlsx)": {"fr": "Exporter Inventaire Général (Excel .xlsx)", "ar": "تصدير الجرد العام (Excel .xlsx)", "en": "Export General Inventory (Excel .xlsx)"},
    "Générer Bilan d'Exploitation (PDF)": {"fr": "Générer Bilan d'Exploitation (PDF)", "ar": "إنشاء بيان الاستغلال (PDF)", "en": "Generate Operating Statement (PDF)"},
    "Édite le bilan analytique officiel avec total facturé, TVA, charges et bénéfice net.": {"fr": "Édite le bilan analytique officiel avec total facturé, TVA, charges et bénéfice net.", "ar": "إنشاء البيان التحليلي الرسمي مع إجمالي الفوترة والضريبة والمصاريف وصافي الربح.", "en": "Generates the official analytical statement with billed total, VAT, expenses and net profit."},
    "Inventaire exporté": {"fr": "Inventaire exporté", "ar": "تم تصدير الجرد", "en": "Inventory exported"},
    "Enregistrer Inventaire Excel": {"fr": "Enregistrer Inventaire Excel", "ar": "حفظ جرد Excel", "en": "Save Excel Inventory"},
    "Enregistrer Bilan Financier PDF": {"fr": "Enregistrer Bilan Financier PDF", "ar": "حفظ البيان المالي PDF", "en": "Save Financial Statement PDF"},
    "Bilan généré": {"fr": "Bilan généré", "ar": "تم إنشاء البيان", "en": "Statement generated"},
    "Supprimer ou désactiver ce produit ?": {"fr": "Supprimer ou désactiver ce produit ?", "ar": "هل تريد حذف هذا المنتج أو تعطيله؟", "en": "Delete or disable this product?"},
})

class Translator:
    """Singleton translation manager supporting French (LTR) and Arabic (RTL)."""

    _instance: Optional["Translator"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.current_locale = "fr"
        self._catalogs: Dict[str, Dict[str, str]] = {}
        self._load_catalogs()
        self._initialized = True

    def _load_catalogs(self):
        from frigo_gestion_pro.app.utils.assets import i18n_dir
        current_dir = str(i18n_dir())
        for loc in ["fr", "ar", "en"]:
            cat_path = os.path.join(current_dir, f"{loc}.json")
            if os.path.isfile(cat_path):
                try:
                    with open(cat_path, "r", encoding="utf-8") as f:
                        self._catalogs[loc] = json.load(f)
                except Exception as e:
                    logger.error(f"Failed loading translation catalog '{loc}': {e}")
                    self._catalogs[loc] = {}
            else:
                self._catalogs[loc] = {}

    def set_locale(self, locale: str):
        if locale in ["fr", "ar", "en"]:
            self.current_locale = locale

    def get_locale(self) -> str:
        return self.current_locale

    def set_language(self, language: str):
        self.set_locale(language)

    def get_language(self) -> str:
        return self.get_locale()

    @property
    def active_language(self) -> str:
        return self.current_locale

    @property
    def language(self) -> str:
        return self.current_locale

    def is_rtl(self) -> bool:
        return self.current_locale == "ar"

    def t(self, key: str, default: Optional[str] = None, **kwargs: Any) -> str:
        """Translates a key into current locale, falling back to French or default."""
        catalog = self._catalogs.get(self.current_locale, {})
        # Explicit in-code overrides are also valid translation keys. This keeps
        # newly hardened UI strings available even when a JSON catalog predates
        # the key, while still allowing JSON catalogs to take precedence.
        val = catalog.get(key)
        if val is None:
            override = _LITERAL_OVERRIDES.get(key, {})
            val = override.get(self.current_locale)
        if val is None:
            # Fallback to French
            val = self._catalogs.get("fr", {}).get(key)
        if val is None:
            val = _LITERAL_OVERRIDES.get(key, {}).get("fr", default if default is not None else key)

        if kwargs and isinstance(val, str):
            try:
                val = val.format(**kwargs)
            except Exception:
                pass
        return val

    def get(self, key: str, default: Optional[str] = None, **kwargs: Any) -> str:
        """Alias for t()."""
        return self.t(key, default, **kwargs)

    def translate_text(self, text: str) -> str:
        """Translate a literal UI string by matching it against catalog values.

        This provides a safe compatibility layer for legacy views whose labels
        were created as literal French strings instead of translation keys.
        Dynamic values and user-entered data are intentionally left unchanged.
        """
        if not isinstance(text, str) or not text.strip():
            return text
        normalized = text.strip()
        # Preserve simple rich-text wrappers while translating visible text.
        rich_match = re.fullmatch(r"(<[^>]+>)(.*?)(</[^>]+>)", normalized, flags=re.S)
        if rich_match:
            inner = self.translate_text(rich_match.group(2))
            return rich_match.group(1) + inner + rich_match.group(3)
        override = _LITERAL_OVERRIDES.get(normalized, {}).get(self.current_locale)
        if override is not None:
            prefix = text[: len(text) - len(text.lstrip())]
            suffix = text[len(text.rstrip()):]
            return prefix + override + suffix
        target = self._catalogs.get(self.current_locale, {})
        french = self._catalogs.get("fr", {})

        # Reverse-resolve already translated labels so repeated FR/AR/EN switches
        # always use the stable source key rather than the previous display value.
        for source_key, translations in _LITERAL_OVERRIDES.items():
            if isinstance(translations, dict):
                for locale_value in translations.values():
                    if isinstance(locale_value, str) and locale_value.strip() == normalized:
                        resolved = translations.get(self.current_locale)
                        if isinstance(resolved, str):
                            prefix = text[: len(text) - len(text.lstrip())]
                            suffix = text[len(text.rstrip()):]
                            return prefix + resolved + suffix
        for source_key, fr_value in french.items():
            if not isinstance(fr_value, str):
                continue
            for locale_name, locale_catalog in self._catalogs.items():
                locale_value = locale_catalog.get(source_key)
                if isinstance(locale_value, str) and locale_value.strip() == normalized:
                    resolved = target.get(source_key, fr_value)
                    if isinstance(resolved, str):
                        prefix = text[: len(text) - len(text.lstrip())]
                        suffix = text[len(text.rstrip()):]
                        return prefix + resolved + suffix
        for key, fr_value in french.items():
            if isinstance(fr_value, str) and fr_value.strip() == normalized:
                value = target.get(key)
                if isinstance(value, str):
                    prefix = text[: len(text) - len(text.lstrip())]
                    suffix = text[len(text.rstrip()):]
                    return prefix + value + suffix

        # Safe fallback for legacy labels written as "French / Arabic".
        # It prevents mixed-language screens even where an old view has no key yet.
        if "/" in normalized and re.search(r"[\u0600-\u06FF]", normalized):
            pieces = [part.strip() for part in normalized.split("/") if part.strip()]
            arabic_piece = next((part for part in pieces if re.search(r"[\u0600-\u06FF]", part)), None)
            latin_pieces = [part for part in pieces if not re.search(r"[\u0600-\u06FF]", part)]
            if self.current_locale == "ar" and arabic_piece:
                return arabic_piece
            if self.current_locale == "en" and latin_pieces:
                return latin_pieces[0]
        return text

    def format_arabic_for_pdf(self, text: str) -> str:
        """Prepares Arabic text for PDF rendering by shaping ligatures and reversing RTL bidirectionality."""
        if not text or not HAS_ARABIC_SUPPORT:
            return text
        from frigo_gestion_pro.app.utils.text import strip_bidi_controls

        text = strip_bidi_controls(text)
        try:
            reshaped = arabic_reshaper.reshape(text)
            bidi_text = get_display(reshaped)
            return bidi_text
        except Exception:
            return text


_translator_instance: Optional[Translator] = None


def get_translator() -> Translator:
    global _translator_instance
    if _translator_instance is None:
        _translator_instance = Translator()
    return _translator_instance


def t(key: str, default: Optional[str] = None, **kwargs: Any) -> str:
    return get_translator().t(key, default, **kwargs)


# Message-box copy that views pass as literal French text. Registered here so
# Arabic and English users see translated dialogs (see ui/message_localization).
_LITERAL_OVERRIDES.update({
    "Ce client n'a aucun solde dû.": {"ar": "هذا العميل ليس عليه أي رصيد مستحق.", "en": "This customer has no outstanding balance."},
    "Désactiver cet utilisateur ?": {"ar": "هل تريد تعطيل هذا المستخدم؟", "en": "Deactivate this user?"},
    "Fichier de sauvegarde introuvable sur le disque.": {"ar": "ملف النسخة الاحتياطية غير موجود على القرص.", "en": "Backup file not found on disk."},
    "La base de données a été restaurée avec succès.\nL'application va se rafraîchir.": {"ar": "تمت استعادة قاعدة البيانات بنجاح.\nسيتم تحديث التطبيق.", "en": "The database was restored successfully.\nThe application will refresh."},
    "La description est obligatoire.": {"ar": "الوصف مطلوب.", "en": "Description is required."},
    "Le module de paiement n'est pas disponible.": {"ar": "وحدة الدفع غير متوفرة.", "en": "The payment module is not available."},
    "Le montant doit être supérieur à zéro.": {"ar": "يجب أن يكون المبلغ أكبر من صفر.", "en": "The amount must be greater than zero."},
    "Le montant doit être valide.": {"ar": "يجب أن يكون المبلغ صالحاً.", "en": "The amount must be valid."},
    "Le mot de passe doit comporter au moins 8 caractères.": {"ar": "يجب أن تتكون كلمة المرور من 8 أحرف على الأقل.", "en": "The password must be at least 8 characters."},
    "Le paiement a été enregistré et le solde a été actualisé.": {"ar": "تم تسجيل الدفعة وتحديث الرصيد.", "en": "The payment was recorded and the balance updated."},
    "Les mots de passe ne correspondent pas.": {"ar": "كلمتا المرور غير متطابقتين.", "en": "The passwords do not match."},
    "Paiement": {"ar": "دفعة", "en": "Payment"},
    "Restauration Terminée": {"ar": "اكتملت الاستعادة", "en": "Restore completed"},
    "Supprimer cet employé ?": {"ar": "هل تريد حذف هذا الموظف؟", "en": "Delete this employee?"},
    "Supprimer cette chambre froide ?": {"ar": "هل تريد حذف هذه الغرفة المبردة؟", "en": "Delete this cold chamber?"},
    "Sécurité": {"ar": "الأمان", "en": "Security"},
    "Toutes les configurations (Pays, Devises, Fiscalité, Mentions légales) ont été enregistrées avec succès !": {"ar": "تم حفظ جميع الإعدادات (البلد، العملات، الضرائب، البيانات القانونية) بنجاح!", "en": "All settings (country, currencies, tax, legal notices) were saved successfully!"},
    "Veuillez ajouter au moins un produit.": {"ar": "يرجى إضافة منتج واحد على الأقل.", "en": "Please add at least one product."},
    "Veuillez ajouter au moins une ligne.": {"ar": "يرجى إضافة سطر واحد على الأقل.", "en": "Please add at least one line."},
    "Veuillez choisir un client.": {"ar": "يرجى اختيار عميل.", "en": "Please choose a customer."},
    "Veuillez remplir tous les champs obligatoires (*).": {"ar": "يرجى ملء جميع الحقول الإلزامية (*).", "en": "Please fill in all required fields (*)."},
    "Veuillez remplir tous les champs obligatoires.": {"ar": "يرجى ملء جميع الحقول الإلزامية.", "en": "Please fill in all required fields."},
    "Veuillez sélectionner au moins un lot à sortir.": {"ar": "يرجى اختيار دفعة واحدة على الأقل للإخراج.", "en": "Please select at least one lot to release."},
    "Veuillez sélectionner un client.": {"ar": "يرجى اختيار عميل.", "en": "Please select a customer."},
    "Voulez-vous supprimer cette dépense ?": {"ar": "هل تريد حذف هذه المصروفة؟", "en": "Do you want to delete this expense?"},
    "Êtes-vous sûr de vouloir supprimer ce client ?": {"ar": "هل أنت متأكد من حذف هذا العميل؟", "en": "Are you sure you want to delete this customer?"},
})


# Visible French copy in the main window (sidebar, home hero, KPI cards, the
# country and settings panels). Found by rendering every view in AR and EN.
_LITERAL_OVERRIDES.update({
    "Créer une Sauvegarde Maintenant": {"ar": "إنشاء نسخة احتياطية الآن", "en": "Create a Backup Now"},
    "+ Créer une Sauvegarde Maintenant": {"ar": "+ إنشاء نسخة احتياطية الآن", "en": "+ Create a Backup Now"},
    "Calcul séjour, freinte & frais": {"ar": "حساب مدة التخزين والنقص والرسوم", "en": "Storage duration, shrinkage & fees"},
    "Capacité (kg)": {"ar": "السعة (كغ)", "en": "Capacity (kg)"},
    "Date Entrée": {"ar": "تاريخ الدخول", "en": "Entry date"},
    "Déposant / Client": {"ar": "المودع / العميل", "en": "Depositor / Customer"},
    "Déstockage des marchandises, calcul automatique de la freinte et facturation": {"ar": "إخراج البضائع، وحساب النقص تلقائياً والفوترة", "en": "Goods release, automatic shrinkage calculation and invoicing"},
    "Facturation & état des dettes": {"ar": "الفوترة وحالة الديون", "en": "Invoicing & debt status"},
    "Facturation des prestations d'entreposage, suivi des statuts d'encaissement et TVA": {"ar": "فوترة خدمات التخزين، ومتابعة حالات التحصيل والضريبة", "en": "Storage service invoicing, collection status and VAT tracking"},
    "Français (FR)": {"ar": "الفرنسية (FR)", "en": "French (FR)"},
    "Hygrométrie (%)": {"ar": "الرطوبة (%)", "en": "Humidity (%)"},
    "Identification machine matérielle, activation cryptographique Ed25519 et statut de licence": {"ar": "تعريف الجهاز، وتفعيل تشفير Ed25519، وحالة الترخيص", "en": "Hardware identification, Ed25519 cryptographic activation and licence status"},
    "Licence requise": {"ar": "ترخيص مطلوب", "en": "Licence required"},
    "Aucune licence valide n'est activée. Veuillez activer votre licence pour utiliser FrigoManager.": {"ar": "لم يتم تفعيل أي ترخيص صالح. يرجى تفعيل ترخيصك لاستخدام FrigoManager.", "en": "No valid licence is activated. Please activate your licence to use FrigoManager."},
    "Fermer": {"ar": "إغلاق", "en": "Close"},
    "Inventaire des lots en chambre froide, suivi des poids et durées de conservation": {"ar": "جرد الدفعات في الغرف المبردة، ومتابعة الأوزان ومدد الحفظ", "en": "Cold-room lot inventory, weight and shelf-life tracking"},
    "Payé (DZD)": {"ar": "مدفوع (DZD)", "en": "Paid (DZD)"},
    "Registre des encaissements clients, imputation des factures et reçus de caisse": {"ar": "سجل تحصيل العملاء، وربط الفواتير وإيصالات الصندوق", "en": "Customer collections register, invoice allocation and cash receipts"},
    "Registre du Commerce (RC):": {"ar": "السجل التجاري (RC):", "en": "Trade register (RC):"},
    "Réception des marchandises, attribution des lots et émission des Bons d'Entrée": {"ar": "استلام البضائع وتخصيص الدفعات وإصدار سندات الدخول", "en": "Goods receipt, lot allocation and entry slips"},
    "Répertoire commercial des déposants, suivi des soldes et créances": {"ar": "دليل المودعين والعملاء، ومتابعة الأرصدة والمستحقات", "en": "Customer directory, balances and receivables tracking"},
    "Rôle": {"ar": "الدور", "en": "Role"},
    "Rôle: OWNER": {"ar": "الدور: OWNER", "en": "Role: OWNER"},
    "Sauvegardes sécurisées de la base de données, vérification d'intégrité SHA-256 et restauration": {"ar": "نسخ احتياطية آمنة لقاعدة البيانات، والتحقق من السلامة بـ SHA-256 والاستعادة", "en": "Secure database backups, SHA-256 integrity checks and restore"},
    "Stock & Lots Actifs": {"ar": "المخزون والدفعات النشطة", "en": "Stock & Active Lots"},
    "Stock Actuel (kg)": {"ar": "المخزون الحالي (كغ)", "en": "Current stock (kg)"},
    "Suivi technique des chambres froides, gestion des capacités et températures": {"ar": "المتابعة التقنية للغرف المبردة وإدارة السعات ودرجات الحرارة", "en": "Cold-room technical follow-up, capacity and temperature management"},
    "Taux indicatif standard. Règle fiscale locale à vérifier impérativement selon le régime et la loi de finances en vigueur.": {"ar": "نسبة مرجعية قياسية. يجب التحقق من القاعدة الضريبية المحلية حسب النظام وقانون المالية السارية.", "en": "Standard reference rate. Verify the local tax rule against the applicable regime and finance law."},
    "Vue globale d'exploitation, taux d'occupation et indicateurs financiers": {"ar": "نظرة عامة على التشغيل ونسبة الإشغال والمؤشرات المالية", "en": "Operations overview, occupancy rate and financial indicators"},
    "🇨🇮 Côte d’Ivoire (CI) - XOF": {"ar": "🇨🇮 ساحل العاج (CI) - XOF", "en": "🇨🇮 Ivory Coast (CI) - XOF"},
    "🇩🇿 Algérie (DZ) - DZD": {"ar": "🇩🇿 الجزائر (DZ) - DZD", "en": "🇩🇿 Algeria (DZ) - DZD"},
    "🇸🇳 Sénégal (SN) - XOF": {"ar": "🇸🇳 السنغال (SN) - XOF", "en": "🇸🇳 Senegal (SN) - XOF"},
    "🏢 Profil & Mentions Légales": {"ar": "🏢 الملف والبيانات القانونية", "en": "🏢 Profile & Legal Notices"},
    "👥 Utilisateurs & Sécurité": {"ar": "👥 المستخدمون والأمان", "en": "👥 Users & Security"},
    "📊 Fiscalité & TVA": {"ar": "📊 الضرائب والرسوم", "en": "📊 Tax & VAT"},
    "🌍 Pays & Devises": {"ar": "🌍 البلد والعملات", "en": "🌍 Country & Currencies"},
    "Connecté:": {"ar": "متصل:", "en": "Logged in:"},
    "Français": {"ar": "الفرنسية", "en": "French"},
    "Enregistrer le paiement du solde client": {"ar": "تسجيل دفعة رصيد العميل", "en": "Record customer balance payment"},
})


# Dialog labels found by rendering every dialog in AR and EN.
_LITERAL_OVERRIDES.update({
    "Chambre Froide": {"ar": "الغرفة المبردة", "en": "Cold Chamber"},
    "Poids Brut (kg) *": {"ar": "الوزن الإجمالي (كغ) *", "en": "Gross weight (kg) *"},
    "Produit": {"ar": "المنتج", "en": "Product"},
    "Unité de Tarification": {"ar": "وحدة التسعير", "en": "Pricing unit"},
    "Chambre": {"ar": "الغرفة", "en": "Chamber"},
    "Date Entrée": {"ar": "تاريخ الدخول", "en": "Entry date"},
    "Frais Estimés": {"ar": "الرسوم التقديرية", "en": "Estimated fees"},
    "N° Lot": {"ar": "رقم الدفعة", "en": "Lot No."},
    "Sortie Poids (kg) *": {"ar": "وزن الإخراج (كغ) *", "en": "Exit weight (kg) *"},
    "Sélection": {"ar": "الاختيار", "en": "Selection"},
    "Désignation Prestation": {"ar": "بيان الخدمة", "en": "Service description"},
    "Quantité": {"ar": "الكمية", "en": "Quantity"},
})


# Country tax disclaimers shown under the tax settings (stored raw, shown translated).
_LITERAL_OVERRIDES.update({
    "Taux indicatif de 19% (ou 9% / exonéré selon régime agricole/frigorifique). À vérifier localement.": {"ar": "نسبة إرشادية 19% (أو 9% / معفى حسب النظام الفلاحي أو التبريد). يجب التحقق محلياً.", "en": "Indicative rate 19% (or 9% / exempt depending on the agricultural or cold-storage regime). Verify locally."},
    "Taux normal indicatif de 20% (ou 10% / 14% selon prestation). À vérifier localement avec votre comptable agréé.": {"ar": "النسبة العادية الإرشادية 20% (أو 10% / 14% حسب الخدمة). يجب التحقق محلياً مع محاسبك المعتمد.", "en": "Indicative standard rate 20% (or 10% / 14% depending on the service). Verify locally with your certified accountant."},
    "Taux standard indicatif de 16%. À vérifier selon le Code Général des Impôts mauritanien.": {"ar": "النسبة القياسية الإرشادية 16%. يجب التحقق حسب المدونة العامة للضرائب الموريتانية.", "en": "Indicative standard rate 16%. Verify against the Mauritanian General Tax Code."},
    "Taux normal indicatif de 18% (UEMOA). À vérifier localement selon le régime fiscal applicable.": {"ar": "النسبة العادية الإرشادية 18% (الاتحاد النقدي لغرب أفريقيا). يجب التحقق محلياً حسب النظام الضريبي المطبق.", "en": "Indicative standard rate 18% (WAEMU/UEMOA). Verify locally according to the applicable tax regime."},
    "Taux standard indicatif de 18% (UEMOA). À vérifier auprès de la Direction Générale des Impôts (DGI).": {"ar": "النسبة القياسية الإرشادية 18% (الاتحاد النقدي لغرب أفريقيا). يجب التحقق لدى المديرية العامة للضرائب.", "en": "Indicative standard rate 18% (WAEMU/UEMOA). Verify with the General Directorate of Taxes (DGI)."},
    "Taux légal indicatif de 19.25% (17.5% TVA + 10% CAC). À vérifier selon le Code Général des Impôts camerounais.": {"ar": "النسبة القانونية الإرشادية 19.25% (17.5% ضريبة القيمة المضافة + 10% CAC). يجب التحقق حسب المدونة العامة للضرائب الكاميرونية.", "en": "Indicative legal rate 19.25% (17.5% VAT + 10% CAC). Verify against the Cameroonian General Tax Code."},
    "Taux général standard indicatif de 14% (مصلحة الضرائب المصرية ETA). À vérifier localement.": {"ar": "النسبة العامة القياسية الإرشادية 14% (مصلحة الضرائب المصرية ETA). يجب التحقق محلياً.", "en": "Indicative general standard rate 14% (Egyptian Tax Authority ETA). Verify locally."},
    "Taux standard indicatif de 15% (هيئة الزكاة والضريبة والجمارك ZATCA). À vérifier localement.": {"ar": "النسبة القياسية الإرشادية 15% (هيئة الزكاة والضريبة والجمارك ZATCA). يجب التحقق محلياً.", "en": "Indicative standard rate 15% (ZATCA). Verify locally."},
    "Taux fiscal indicatif non préconfiguré. Le régime fiscal libyen doit être vérifié localement avant facturation.": {"ar": "النسبة الضريبية الإرشادية غير مُعدّة مسبقاً. يجب التحقق من النظام الضريبي الليبي محلياً قبل الفوترة.", "en": "Indicative tax rate not preconfigured. The Libyan tax regime must be verified locally before invoicing."},
    "Taux indicatif standard. Règle fiscale locale à vérifier impérativement selon le régime et la loi de finances en vigueur.": {"ar": "نسبة مرجعية قياسية. يجب التحقق من القاعدة الضريبية المحلية حسب النظام وقانون المالية السارية.", "en": "Standard reference rate. Verify the local tax rule against the applicable regime and finance law."},
})


# Home tiles, navigation, KPI titles and settings labels seen untranslated on screen.
_LITERAL_OVERRIDES.update({
    "Tableau de Bord": {"ar": "لوحة القيادة", "en": "Dashboard"},
    "Vue analytique, KPIs & graphiques": {"ar": "تحليل ومؤشرات ورسوم بيانية", "en": "Analytics, KPIs & charts"},
    "Clients & Déposants": {"ar": "العملاء والمودعون", "en": "Customers & Depositors"},
    "Comptes, soldes & coordonnées": {"ar": "الحسابات والأرصدة وبيانات الاتصال", "en": "Accounts, balances & contact details"},
    "Produits & Tarifs": {"ar": "المنتجات والتعريفات", "en": "Products & Rates"},
    "Tarification par kg/jour, freinte": {"ar": "التسعير لكل كغ/يوم والنقص", "en": "Pricing per kg/day, shrinkage"},
    "Chambres Froides": {"ar": "الغرف المبردة", "en": "Cold Chambers"},
    "Gestion capacité & températures": {"ar": "إدارة السعة ودرجات الحرارة", "en": "Capacity & temperature management"},
    "Stock & Lots Actifs": {"ar": "المخزون والدفعات النشطة", "en": "Stock & Active Lots"},
    "Traçabilité des lots et palettes": {"ar": "تتبع الدفعات والمنصات", "en": "Lot and pallet traceability"},
    "Bons d'Entrée": {"ar": "سندات الدخول", "en": "Entry Slips"},
    "Réception, pesage & enregistrement": {"ar": "الاستلام والوزن والتسجيل", "en": "Receipt, weighing & recording"},
    "Bons de Sortie": {"ar": "سندات الخروج", "en": "Exit Slips"},
    "Calcul séjour, freinte & frais": {"ar": "حساب مدة التخزين والنقص والرسوم", "en": "Storage duration, shrinkage & fees"},
    "Factures Commerciales": {"ar": "الفواتير التجارية", "en": "Commercial Invoices"},
    "Facturation & état des dettes": {"ar": "الفوترة وحالة الديون", "en": "Invoicing & debt status"},
    "Encaissements": {"ar": "التحصيلات", "en": "Collections"},
    "Paiements espèces, chèques & reçus": {"ar": "الدفعات النقدية والشيكات والإيصالات", "en": "Cash & cheque payments and receipts"},
    "Charges & Dépenses": {"ar": "المصاريف والتكاليف", "en": "Expenses & Charges"},
    "Électricité, entretien, consommables": {"ar": "الكهرباء والصيانة والمواد الاستهلاكية", "en": "Electricity, maintenance & consumables"},
    "Personnel & Paie": {"ar": "الموظفون والرواتب", "en": "Staff & Payroll"},
    "Employés, salaires et avances": {"ar": "الموظفون والرواتب والتسبيقات", "en": "Employees, salaries and advances"},
    "Suivi Températures": {"ar": "متابعة درجات الحرارة", "en": "Temperature Tracking"},
    "Relevés quotidiens & conformité": {"ar": "القراءات اليومية والمطابقة", "en": "Daily readings & compliance"},
    "Rapports & Exports": {"ar": "التقارير والتصدير", "en": "Reports & Exports"},
    "Bilan comptable, PDF & Excel": {"ar": "البيان المحاسبي وPDF وExcel", "en": "Accounting statement, PDF & Excel"},
    "Sauvegardes Base": {"ar": "نسخ قاعدة البيانات الاحتياطية", "en": "Database Backups"},
    "Sécurité des données SQLite": {"ar": "أمان بيانات SQLite", "en": "SQLite data security"},
    "Paramètres Généraux": {"ar": "الإعدادات العامة", "en": "General Settings"},
    "Société, TVA, utilisateurs & rôles": {"ar": "الشركة والضريبة والمستخدمون والصلاحيات", "en": "Company, tax, users & roles"},
    "Licence Logiciel": {"ar": "ترخيص البرنامج", "en": "Software Licence"},
    "Activation & clé d'enregistrement": {"ar": "التفعيل ومفتاح التسجيل", "en": "Activation & registration key"},
    "Accueil & Vue Générale": {"ar": "الرئيسية ونظرة عامة", "en": "Home & Overview"},
    "Comptabilité & Bilan": {"ar": "المحاسبة والميزانية", "en": "Accounting & Balance"},
    "Gestion du Personnel": {"ar": "إدارة الموظفين", "en": "Staff Management"},
    "Dépenses d'Exploitation": {"ar": "مصاريف التشغيل", "en": "Operating Expenses"},
    "Restaurer depuis Fichier...": {"ar": "استعادة من ملف...", "en": "Restore from file..."},
    "Excel (.xlsx)": {"ar": "Excel (.xlsx)", "en": "Excel (.xlsx)"},
    "TOTAL ENCAISSÉ": {"ar": "إجمالي المحصّل", "en": "TOTAL COLLECTED"},
    "CHIFFRE D'AFFAIRES": {"ar": "رقم الأعمال", "en": "REVENUE"},
    "CRÉANCES CLIENTS": {"ar": "مستحقات العملاء", "en": "CUSTOMER RECEIVABLES"},
    "TAUX D'OCCUPATION": {"ar": "نسبة الإشغال", "en": "OCCUPANCY RATE"},
    "Tarification par kg/jour, freinte": {"ar": "التسعير لكل كغ/يوم والنقص", "en": "Pricing per kg/day, shrinkage"},
    "Taux de TVA indicatif:": {"ar": "نسبة الضريبة الإرشادية:", "en": "Indicative tax rate:"},
    "Paiement": {"ar": "دفعة", "en": "Payment"},
    "DA": {"ar": "د.ج", "en": "DZD"},
})


# Version badge on the home screen: always shows the real application version.
_LITERAL_OVERRIDES.update({
    "app_version_badge": {"fr": "Version {version}", "ar": "الإصدار {version}", "en": "Version {version}"},
})
