import React, { createContext, useContext, useState, useEffect } from 'react';

export type Language = 'ar' | 'fr' | 'en';

export type TranslationKey =
  // Sidebar
  | 'sidebar.dashboard'
  | 'sidebar.pos'
  | 'sidebar.stock'
  | 'sidebar.marketplace'
  | 'sidebar.categories'
  | 'sidebar.sales'
  | 'sidebar.purchases'
  | 'sidebar.customers'
  | 'sidebar.suppliers'
  | 'sidebar.cash'
  | 'sidebar.movements'
  | 'sidebar.barcodes'
  | 'sidebar.reports'
  | 'sidebar.mechanics'
  | 'sidebar.mechanic_dashboard'
  | 'sidebar.settings'
  | 'sidebar.mainMenu'
  | 'sidebar.menuPrincipal'
  | 'sidebar.currency'
  | 'sidebar.currencyLabel'
  | 'sidebar.user'
  | 'sidebar.connected'
  | 'sidebar.online'
  | 'sidebar.badgeSale'
  | 'sidebar.badgeBourse'
  | 'sidebar.badgeWorkshop'

  // Periods
  | 'period.today'
  | 'period.week'
  | 'period.month'

  // Navbar
  | 'navbar.searchPlaceholder'
  | 'navbar.camera'
  | 'navbar.alerts'
  | 'navbar.cash'
  | 'navbar.baseSync'
  | 'navbar.logout'
  | 'navbar.superAdmin'
  | 'navbar.subscription'
  | 'navbar.lightMode'
  | 'navbar.darkMode'
  | 'navbar.profile'
  | 'navbar.enterKey'

  // Auth & Pricing
  | 'auth.title'
  | 'auth.subtitle'
  | 'auth.loginTab'
  | 'auth.registerTab'
  | 'auth.plansTab'
  | 'auth.email'
  | 'auth.password'
  | 'auth.storeName'
  | 'auth.ownerName'
  | 'auth.phone'
  | 'auth.wilaya'
  | 'auth.loginBtn'
  | 'auth.registerBtn'
  | 'auth.baridiMobTitle'
  | 'auth.ccpRip'
  | 'auth.copyRip'
  | 'auth.copied'
  | 'auth.choosePlan'
  | 'auth.selectedPlan'
  | 'auth.freeTrialBadge'
  | 'auth.forgotPassword'
  | 'auth.resetPassword'
  | 'auth.guestBuyerBtn'
  | 'auth.guestBuyerBadge'
  | 'auth.or'
  | 'auth.currencyTitle'
  | 'auth.receiptUpload'
  | 'auth.receiptUploadHint'
  | 'auth.whatsappValidate'
  | 'auth.expiredTitle'
  | 'auth.expiredSubtitle'
  | 'auth.renewNow'
  | 'auth.euroPayment'
  | 'auth.euroPaymentDesc'
  | 'auth.subscribeWhatsapp'
  | 'auth.logoutChangeAccount'
  | 'auth.choose'
  | 'auth.selected'
  | 'auth.planSelected'
  | 'auth.chooseThisPlan'
  | 'auth.bestOffer'
  | 'auth.month'
  | 'auth.perMonth'
  | 'auth.equivalent'
  | 'auth.createStoreTitle'
  | 'auth.createStoreBtn'
  | 'auth.creatingStore'
  | 'auth.orDirectPayment'
  | 'auth.supportWhatsapp'
  | 'auth.chooseCurrency'
  | 'auth.ripLabel'
  | 'auth.copyRipBtn'
  | 'auth.copiedRipBtn'
  | 'auth.uploadReceipt'
  | 'auth.uploadReceiptHint'
  | 'auth.maxSize10MB'
  | 'auth.readyToSend'
  | 'auth.validatePlanWhatsapp'
  | 'auth.usdtWalletLabel'
  | 'auth.copyWallet'
  | 'auth.copiedWallet'
  | 'auth.uploadUsdtProof'
  | 'auth.uploadUsdtProofHint'
  | 'auth.storeLabel'
  | 'auth.managerLabel'
  | 'auth.oldPlanLabel'
  | 'auth.pricingTitle'
  | 'auth.freeTrialFullAccess'
  | 'auth.choosePlanForStore'
  | 'auth.allPlansInclude'
  | 'auth.selectedPlanLabel'
  | 'auth.storeNameLabel'
  | 'auth.ownerNameLabel'
  | 'auth.phoneLabel'
  | 'auth.emailLabel'
  | 'auth.passwordLabel'
  | 'auth.passwordMinLength'
  | 'auth.freeTrial7Days'
  | 'auth.freeTrialNoCard'
  | 'auth.freeTrialEnjoy'
  | 'auth.signInBtn'
  | 'auth.signingIn'
  | 'auth.guestBuyerDesc'
  | 'auth.newStoreDiscoverPlans'
  | 'auth.resetPasswordTitle'
  | 'auth.resetPasswordDesc'
  | 'auth.sendResetLink'
  | 'auth.sendingResetLink'
  | 'auth.backToLogin'
  | 'auth.superAdminLink'
  | 'auth.superAdminHint'
  | 'auth.fillRequiredFields'
  | 'auth.passwordTooShort'
  | 'auth.storeCreatedSuccess'
  | 'auth.uploadReceiptError'
  | 'auth.receiptSavedSuccess'
  | 'auth.sendError'

  // Dashboard
  | 'dashboard.title'
  | 'dashboard.subtitle'
  | 'dashboard.revenue'
  | 'dashboard.registeredInvoices'
  | 'dashboard.grossMargin'
  | 'dashboard.estimatedProfit'
  | 'dashboard.references'
  | 'dashboard.viewLowStock'
  | 'dashboard.customerDebts'
  | 'dashboard.manageCustomerCredits'
  | 'dashboard.quickActions'
  | 'dashboard.quickActionsSub'
  | 'dashboard.newSale'
  | 'dashboard.addPart'
  | 'dashboard.cashManagement'
  | 'dashboard.topSellingTitle'
  | 'dashboard.topSellingSub'
  | 'dashboard.noSalesData'
  | 'dashboard.criticalStock'
  | 'dashboard.criticalStockSub'
  | 'dashboard.allStockHealthy'
  | 'dashboard.shelf'
  | 'dashboard.remaining'
  | 'dashboard.min'
  | 'dashboard.todaySales'
  | 'dashboard.monthlyRevenue'
  | 'dashboard.netMargin'
  | 'dashboard.totalParts'
  | 'dashboard.lowStockAlerts'
  | 'dashboard.recentSales'
  | 'dashboard.topProducts'
  | 'dashboard.newPurchase'
  | 'dashboard.noSalesYet'

  // Marketplace & Hubs
  | 'marketplace.title'
  | 'marketplace.subtitle'
  | 'marketplace.tagline'
  | 'marketplace.myOrders'
  | 'marketplace.cart'
  | 'marketplace.searchPlaceholder'
  | 'marketplace.aiScanBtn'
  | 'marketplace.aiScanTitle'
  | 'marketplace.allCountries'
  | 'marketplace.countryFilter'
  | 'marketplace.allHubs'
  | 'marketplace.allCategories'
  | 'marketplace.tabAll'
  | 'marketplace.tabRetail'
  | 'marketplace.tabWholesale'
  | 'marketplace.viewRetail'
  | 'marketplace.viewWholesale'
  | 'marketplace.importerBadge'
  | 'marketplace.partnerBadge'
  | 'marketplace.inStock'
  | 'marketplace.onOrder'
  | 'marketplace.addToCart'
  | 'marketplace.callDirect'
  | 'marketplace.negotiateWhatsApp'
  | 'marketplace.unpublish'
  | 'marketplace.publish'
  | 'marketplace.publishSuccess'
  | 'marketplace.unpublishSuccess'
  | 'marketplace.noPartsFound'
  | 'marketplace.noPartsFoundHint'
  | 'marketplace.launchAiSearch'
  | 'marketplace.activeFilter'
  | 'marketplace.clearFilter'
  | 'marketplace.partnerBrandsTitle'
  | 'marketplace.partnerBrandsSubtitle'
  | 'marketplace.officialPartners'
  | 'marketplace.viewPartnerProducts'
  | 'marketplace.contactPartner'
  | 'marketplace.partnerTierPlatinum'
  | 'marketplace.partnerTierGold'
  | 'marketplace.partnerTierSilver'

  // Inventory & Stock
  | 'stock.title'
  | 'stock.addPart'
  | 'stock.search'
  | 'stock.allCategories'
  | 'stock.allBrands'
  | 'stock.oemRef'
  | 'stock.barcode'
  | 'stock.name'
  | 'stock.brand'
  | 'stock.category'
  | 'stock.stock'
  | 'stock.purchasePrice'
  | 'stock.retailPrice'
  | 'stock.wholesalePrice'
  | 'stock.actions'
  | 'stock.edit'
  | 'stock.delete'
  | 'stock.printBarcode'
  | 'stock.publishToMarketplace'
  | 'stock.publishedBadge'
  | 'stock.unpublishedBadge'
  | 'stock.lowStock'
  | 'stock.outOfStock'
  | 'stock.shelfLocation'
  | 'stock.models'
  | 'stock.referencesCount'
  | 'stock.subtitle'
  | 'stock.exportCsv'
  | 'stock.exportCsvTitle'
  | 'stock.newPartBtn'
  | 'stock.filterSearchPlaceholder'
  | 'stock.allCategoriesOption'
  | 'stock.allBrandsOption'
  | 'stock.allStockLevels'
  | 'stock.lowStockOnly'
  | 'stock.availableOnly'
  | 'stock.thDesignation'
  | 'stock.thCategoryBrand'
  | 'stock.thCompatibility'
  | 'stock.thStockShelf'
  | 'stock.thPurchasePrice'
  | 'stock.thRetailPrice'
  | 'stock.thMarketplace'
  | 'stock.thActions'
  | 'stock.noPartsFound'
  | 'stock.unit'
  | 'stock.noShelf'
  | 'stock.wholesaleShort'
  | 'stock.syncing'
  | 'stock.published'
  | 'stock.publish'
  | 'stock.printBarcodeTooltip'
  | 'stock.editTooltip'
  | 'stock.deleteTooltip'
  | 'stock.deleteConfirm'

  // POS & Sales
  | 'pos.title'
  | 'pos.cart'
  | 'pos.selectCustomer'
  | 'pos.standardCustomer'
  | 'pos.subtotal'
  | 'pos.discount'
  | 'pos.total'
  | 'pos.paidAmount'
  | 'pos.remainingDebt'
  | 'pos.paymentCash'
  | 'pos.paymentCheck'
  | 'pos.paymentCcp'
  | 'pos.paymentCredit'
  | 'pos.validateSale'
  | 'pos.clearCart'
  | 'pos.emptyCart'
  | 'pos.scanBarcodePlaceholder'
  | 'pos.barcodeScannerTitle'
  | 'pos.barcodeScannerSub'
  | 'pos.walkInCustomer'
  | 'pos.itemsCount'
  | 'pos.clearCartBtn'
  | 'pos.customerLabel'
  | 'pos.cartEmptyMessage'
  | 'pos.unitPriceShort'
  | 'pos.globalDiscount'
  | 'pos.amountGiven'
  | 'pos.netToPay'
  | 'pos.dueDebt'
  | 'pos.changeDue'
  | 'pos.checkoutBtn'
  | 'pos.invoiceCreatedSuccess'
  | 'pos.printPdfBtn'
  | 'pos.searchPlaceholder'
  | 'pos.allCategories'
  | 'pos.allBrands'
  | 'pos.quickScanCamera'
  | 'pos.priceRetail'
  | 'pos.priceWholesale'
  | 'pos.shelf'

  // Sales History
  | 'salesHistory.title'
  | 'salesHistory.subtitle'
  | 'salesHistory.searchPlaceholder'
  | 'salesHistory.allStatuses'
  | 'salesHistory.paidStatus'
  | 'salesHistory.partialStatus'
  | 'salesHistory.creditStatus'
  | 'salesHistory.thInvoiceDate'
  | 'salesHistory.thCustomer'
  | 'salesHistory.thItems'
  | 'salesHistory.thTotal'
  | 'salesHistory.thPaid'
  | 'salesHistory.thRemaining'
  | 'salesHistory.thStatus'
  | 'salesHistory.thActions'
  | 'salesHistory.noSales'
  | 'salesHistory.settleDebt'
  | 'salesHistory.processReturn'
  | 'salesHistory.printInvoice'
  | 'salesHistory.viewDetails'

  // Common & Generic
  | 'common.save'
  | 'common.cancel'
  | 'common.confirm'
  | 'common.delete'
  | 'common.close'
  | 'common.loading'
  | 'common.all'
  | 'common.yes'
  | 'common.no'
  | 'common.da'
  | 'common.details'
  | 'common.status'
  | 'common.date'
  | 'common.total'
  | 'common.qty'
  | 'common.price'
  | 'common.success'
  | 'common.error';

const translations: Record<Language, Record<TranslationKey, string>> = {
  ar: {
    // Sidebar
    'sidebar.dashboard': 'لوحة التحكم',
    'sidebar.pos': 'الصندوق والمبيعات (POS)',
    'sidebar.stock': 'المخزون وقطع الغيار',
    'sidebar.marketplace': 'سوق وبورصة القطع',
    'sidebar.categories': 'الفئات والعلامات التجارية',
    'sidebar.sales': 'الفواتير والمبيعات',
    'sidebar.purchases': 'المشتريات والموردون',
    'sidebar.customers': 'العملاء والديون',
    'sidebar.suppliers': 'الموردون والشركات',
    'sidebar.cash': 'الصندوق والمصاريف',
    'sidebar.movements': 'حركات المخزون',
    'sidebar.barcodes': 'طباعة الباركود والملصقات',
    'sidebar.reports': 'التقارير والإحصائيات',
    'sidebar.mechanics': 'دليل الميكانيكيين (58 ولاية)',
    'sidebar.mechanic_dashboard': 'ورشة الصيانة والتصليح',
    'sidebar.settings': 'الإعدادات والمزامنة',
    'sidebar.mainMenu': 'القائمة الرئيسية',
    'sidebar.menuPrincipal': 'القائمة الرئيسية',
    'sidebar.currency': 'العملة',
    'sidebar.currencyLabel': 'العملة / Devise',
    'sidebar.user': 'المستخدم',
    'sidebar.connected': 'مسؤول • متصل',
    'sidebar.online': 'متصل الآن',
    'sidebar.badgeSale': 'بيع',
    'sidebar.badgeBourse': 'بورصة',
    'sidebar.badgeWorkshop': 'ورشة',

    // Periods
    'period.today': 'اليوم',
    'period.week': 'هذا الأسبوع',
    'period.month': 'هذا الشهر',

    // Navbar
    'navbar.searchPlaceholder': 'بحث برقم القطعة، مرجع OEM أو الباركود...',
    'navbar.camera': 'ماسح الكاميرا',
    'navbar.alerts': 'تنبيهات المخزون',
    'navbar.cash': 'رصيد الصندوق',
    'navbar.baseSync': 'مزامنة السحابة',
    'navbar.logout': 'تسجيل الخروج',
    'navbar.superAdmin': 'إدارة النظام SaaS',
    'navbar.subscription': 'الاشتراك',
    'navbar.lightMode': 'الوضع الفاتح',
    'navbar.darkMode': 'الوضع الليلي',
    'navbar.profile': 'الملف الشخصي',
    'navbar.enterKey': 'إدخال',

    // Auth
    'auth.title': 'جراج مانجر الجزائر',
    'auth.subtitle': 'المنصة الاحترافية الأولى لإدارة محلات قطع غيار السيارات وسوق الجملة',
    'auth.loginTab': 'تسجيل الدخول',
    'auth.registerTab': 'إنشاء متجر جديد (7 أيام مجاناً)',
    'auth.plansTab': 'الأسعار والاشتراكات',
    'auth.email': 'البريد الإلكتروني',
    'auth.password': 'كلمة المرور',
    'auth.storeName': 'اسم المتجر / المحل',
    'auth.ownerName': 'اسم المسير / المالك',
    'auth.phone': 'رقم الهاتف (مثال: 0550...)',
    'auth.wilaya': 'الولاية',
    'auth.loginBtn': 'تسجيل الدخول إلى المتجر',
    'auth.registerBtn': 'تأكيد وإنشاء متجري الآن',
    'auth.baridiMobTitle': 'الدفع عبر بريدي موب (BaridiMob / RIP)',
    'auth.ccpRip': 'رقم الحساب البريدي RIP',
    'auth.copyRip': 'نسخ رقم RIP',
    'auth.copied': 'تم النسخ بنجاح !',
    'auth.choosePlan': 'اختيار هذه الخطة',
    'auth.selectedPlan': 'الخطة المختارة',
    'auth.freeTrialBadge': '7 أيام تجربة مجانية كاملة',
    'auth.forgotPassword': 'نسيت كلمة المرور؟',
    'auth.resetPassword': 'إعادة تعيين كلمة المرور',
    'auth.guestBuyerBtn': 'دخول مجاني للمشترين وكراجات التصليح (Marketplace)',
    'auth.guestBuyerBadge': 'مجاني تماماً للمشترين',
    'auth.or': 'أو',
    'auth.currencyTitle': 'اختر عملة الدفع وطريقة التفعيل',
    'auth.receiptUpload': 'تأكيد بالصورة / إيصال الدفع',
    'auth.receiptUploadHint': 'انقر لاختيار صورة إيصال بريدي موب أو تحويل USDT',
    'auth.whatsappValidate': 'تأكيد وتفعيل الاشتراك عبر واتساب',
    'auth.expiredTitle': 'انتهت فترة الاشتراك التجريبية',
    'auth.expiredSubtitle': 'يرجى تجديد اشتراكك لمواصلة استخدام النظام وسوق قطع الغيار بدون انقطاع',
    'auth.renewNow': 'تجديد الاشتراك الآن',
    'auth.euroPayment': 'الدفع باليورو (€) • Wise / Paysera / بطاقة بنكية',
    'auth.euroPaymentDesc': 'للاشتراك باليورو، يرجى التواصل مباشرة مع فريقنا عبر واتساب للحصول على الحساب البنكي Wise أو Paysera.',
    'auth.subscribeWhatsapp': 'الاشتراك عبر واتساب',
    'auth.logoutChangeAccount': 'تسجيل الخروج / تغيير الحساب',
    'auth.choose': 'اختيار',
    'auth.selected': 'تم الاختيار',
    'auth.planSelected': 'الخطة المختارة',
    'auth.chooseThisPlan': 'اختيار هذه الخطة',
    'auth.bestOffer': 'أفضل عرض',
    'auth.month': 'شهر',
    'auth.perMonth': '/ شهر',
    'auth.equivalent': 'شهرياً معادل',
    'auth.createStoreTitle': 'إنشاء متجرك السحابي SaaS',
    'auth.createStoreBtn': 'إنشاء متجري وتفعيل 7 أيام تجربة مجاناً',
    'auth.creatingStore': 'جاري إنشاء المتجر...',
    'auth.orDirectPayment': 'أو تفعيل ودفع الاشتراك مباشرة عبر الإيصال وواتساب',
    'auth.supportWhatsapp': 'الدعم الفني عبر واتساب',
    'auth.chooseCurrency': '1. اختر عملة الدفع وطريقة التفعيل',
    'auth.ripLabel': 'رقم الحساب البريدي RIP BaridiMob / CCP (الجزائر)',
    'auth.copyRipBtn': 'نسخ رقم RIP',
    'auth.copiedRipBtn': 'تم النسخ !',
    'auth.uploadReceipt': 'صورة إيصال الدفع * (بريدي موب / حوالة)',
    'auth.uploadReceiptHint': 'اضغط لاختيار صورة الإيصال (PNG, JPG, PDF)',
    'auth.maxSize10MB': 'الحد الأقصى 10 ميغابايت',
    'auth.readyToSend': 'جاهز للإرسال والمراجعة',
    'auth.validatePlanWhatsapp': 'تأكيد وتفعيل الاشتراك عبر واتساب',
    'auth.usdtWalletLabel': 'عنوان محفظة USDT (شبكة TRC20)',
    'auth.copyWallet': 'نسخ عنوان المحفظة',
    'auth.copiedWallet': 'تم النسخ !',
    'auth.uploadUsdtProof': 'صورة إثبات تحويل USDT *',
    'auth.uploadUsdtProofHint': 'اضغط لاختيار لقطة الشاشة للتحويل (PNG, JPG, PDF)',
    'auth.storeLabel': 'المتجر :',
    'auth.managerLabel': 'المسؤول :',
    'auth.oldPlanLabel': 'الخطة السابقة :',
    'auth.pricingTitle': 'الأسعار وباقات الاشتراك',
    'auth.freeTrialFullAccess': '7 أيام تجربة مجانية مشمولة لجميع الحسابات (وصول كامل)',
    'auth.choosePlanForStore': 'اختر الباقة المناسبة لمتجرك',
    'auth.allPlansInclude': 'جميع اشتراكاتنا تتضمن وصولاً غير محدود: نقطة البيع POS، إدارة المخزون، الباركود، الفواتير PDF والدعم الفني عبر واتساب.',
    'auth.selectedPlanLabel': 'الباقة المختارة :',
    'auth.storeNameLabel': 'اسم المتجر / الشركة *',
    'auth.ownerNameLabel': 'اسم المسير / المدير *',
    'auth.phoneLabel': 'رقم الهاتف *',
    'auth.emailLabel': 'البريد الإلكتروني *',
    'auth.passwordLabel': 'كلمة المرور *',
    'auth.passwordMinLength': 'كلمة المرور (6 أحرف على الأقل) *',
    'auth.freeTrial7Days': 'تجربة مجانية لمدة 7 أيام مشمولة',
    'auth.freeTrialNoCard': 'وصول فوري لجميع الميزات بدون بطاقة بنكية وبدون إيصال مسبق',
    'auth.freeTrialEnjoy': 'استفد من 7 أيام تجربة مجانية على الباقة. يمكنك الدفع وإرسال الإيصال لاحقاً من لوحة التحكم.',
    'auth.signInBtn': 'تسجيل الدخول',
    'auth.signingIn': 'جاري تسجيل الدخول...',
    'auth.guestBuyerDesc': 'تصفح قطع الغيار بالتجزئة في السوق بدون الحاجة لإنشاء حساب',
    'auth.newStoreDiscoverPlans': 'متجر جديد؟ اكتشف باقات الاشتراك والأسعار',
    'auth.resetPasswordTitle': 'إعادة تعيين كلمة المرور',
    'auth.resetPasswordDesc': 'أدخل بريدك الإلكتروني وسنرسل لك رابطاً لإعادة تعيين كلمة المرور.',
    'auth.sendResetLink': 'إرسال رابط إعادة التعيين',
    'auth.sendingResetLink': 'جاري الإرسال...',
    'auth.backToLogin': '← العودة لتسجيل الدخول',
    'auth.superAdminLink': 'دخول الإدارة العامة Super Admin (إدارة الاشتراكات)',
    'auth.superAdminHint': 'دخول Super Admin: يرجى إدخال البريد الإلكتروني وكلمة المرور الخاصة بالإدارة.',
    'auth.fillRequiredFields': 'يرجى ملء جميع الحقول المطلوبة.',
    'auth.passwordTooShort': 'يجب أن تحتوي كلمة المرور على 6 أحرف على الأقل.',
    'auth.storeCreatedSuccess': 'تم إنشاء المتجر بنجاح ! مرحباً بك في Garage Manager DZ.',
    'auth.uploadReceiptError': 'يرجى تحميل صورة الإيصال (BaridiMob / USDT) للمراجعة.',
    'auth.receiptSavedSuccess': 'تم حفظ الإيصال ! جاري مراجعة الطلب من طرف الإدارة.',
    'auth.sendError': 'خطأ أثناء الإرسال :',

    // Dashboard
    'dashboard.title': 'لوحة التحكم والنشاط العام',
    'dashboard.subtitle': 'إحصائيات المبيعات، المشتريات، الأرباح وتنبيهات المخزون بالدينار الجزائري',
    'dashboard.revenue': 'رقم الأعمال',
    'dashboard.registeredInvoices': 'فواتير مسجلة',
    'dashboard.grossMargin': 'هامش الربح الإجمالي',
    'dashboard.estimatedProfit': 'الربح الصافي التقديري',
    'dashboard.references': 'قطع / مراجع',
    'dashboard.viewLowStock': 'عرض القطع المطلوب إعادة تموينها',
    'dashboard.customerDebts': 'ديون ومستحقات العملاء',
    'dashboard.manageCustomerCredits': 'إدارة ديون ومستحقات الزبائن',
    'dashboard.quickActions': 'العمليات السريعة في الصندوق',
    'dashboard.quickActionsSub': 'روابط مباشرة للعمليات اليومية',
    'dashboard.newSale': 'عملية بيع جديدة (POS)',
    'dashboard.addPart': 'إضافة قطعة غيار',
    'dashboard.cashManagement': 'إدارة الصندوق',
    'dashboard.topSellingTitle': 'أكثر 5 قطع مبيعاً',
    'dashboard.topSellingSub': 'الترتيب حسب حجم المبيعات',
    'dashboard.noSalesData': 'لا توجد بيانات مبيعات مسجلة',
    'dashboard.criticalStock': 'قطع في مستوى مخزون حرج',
    'dashboard.criticalStockSub': 'الكمية أقل من حد التنبيه الأدنى',
    'dashboard.allStockHealthy': 'ممتاز ! جميع مخزونات القطع أعلى من حد التنبيه.',
    'dashboard.shelf': 'الرف / الموقع',
    'dashboard.remaining': 'المتبقي',
    'dashboard.min': 'الحد الأدنى',
    'dashboard.todaySales': 'مبيعات اليوم',
    'dashboard.monthlyRevenue': 'رقم أعمال الشهر',
    'dashboard.netMargin': 'هامش الربح الصافي',
    'dashboard.totalParts': 'إجمالي القطع في المخزن',
    'dashboard.lowStockAlerts': 'تنبيهات نقص المخزون',
    'dashboard.recentSales': 'أحدث عمليات البيع',
    'dashboard.topProducts': 'القطع الأكثر مبيعاً وطلباً',
    'dashboard.newPurchase': 'تسجيل فاتورة شراء',
    'dashboard.noSalesYet': 'لا توجد مبيعات مسجلة حتى الآن',

    // Marketplace
    'marketplace.title': 'بورصة وسوق قطع الغيار الإقليمي',
    'marketplace.subtitle': 'سوق B2B ومراكز التوزيع الكبرى (الجزائر، المغرب، تونس، ليبيا، مصر)',
    'marketplace.tagline': 'تواصل واطلب مباشرة من كبار المستوردين وموزعي الجملة في عين مليلة، العلمة، رويبة والمراكز الإقليمية',
    'marketplace.myOrders': 'طلباتي في السوق',
    'marketplace.cart': 'سلة المشتريات',
    'marketplace.searchPlaceholder': 'بحث بالمرجع OEM، اسم القطعة، الماركة، التوافق...',
    'marketplace.aiScanBtn': 'مسح القطعة بالذكاء الاصطناعي',
    'marketplace.aiScanTitle': 'التعرف على القطعة ومطابقتها عبر كاميرا الذكاء الاصطناعي',
    'marketplace.allCountries': 'جميع الدول (شمال أفريقيا ومصر)',
    'marketplace.countryFilter': 'تصفية حسب الدولة',
    'marketplace.allHubs': 'جميع أسواق الجملة والـ Hubs',
    'marketplace.allCategories': 'جميع الأصناف',
    'marketplace.tabAll': 'جميع العروض والقطع',
    'marketplace.tabRetail': 'سوق التجزئة (محلات قطع الغيار)',
    'marketplace.tabWholesale': 'سوق الجملة والمستوردين (B2B)',
    'marketplace.viewRetail': 'عرض التجزئة',
    'marketplace.viewWholesale': 'عرض الجملة والاستيراد',
    'marketplace.importerBadge': 'مستورد معتمد / موزع جملة',
    'marketplace.partnerBadge': 'علامة شريكة رسمية',
    'marketplace.inStock': 'متوفر في المخزن',
    'marketplace.onOrder': 'حسب الطلب',
    'marketplace.addToCart': 'إضافة إلى السلة والطلب',
    'marketplace.callDirect': 'اتصال هاتفي',
    'marketplace.negotiateWhatsApp': 'مراسلة عبر واتساب',
    'marketplace.unpublish': 'سحب من البورصة',
    'marketplace.publish': 'نشر في البورصة',
    'marketplace.publishSuccess': 'تم نشر القطعة في السوق بنجاح',
    'marketplace.unpublishSuccess': 'تم سحب القطعة من السوق',
    'marketplace.noPartsFound': 'لم يتم العثور على قطع غيار مطابقة',
    'marketplace.noPartsFoundHint': 'جرب تغيير معايير البحث، الدولة، أو استخدم التعرف البصري بالذكاء الاصطناعي',
    'marketplace.launchAiSearch': 'بدء البحث بصورة القطعة (Gemini AI)',
    'marketplace.activeFilter': 'البحث النشط:',
    'marketplace.clearFilter': 'مسح البحث',
    'marketplace.partnerBrandsTitle': 'العلامات والموردون الشركاء المعتمدون',
    'marketplace.partnerBrandsSubtitle': 'شركات ومصانع قطع الغيار الرسمية ومستودعات التوزيع الموثوقة',
    'marketplace.officialPartners': 'الشركاء الرسميون',
    'marketplace.viewPartnerProducts': 'تصفح منتجات الشريك',
    'marketplace.contactPartner': 'تواصل مع الشريك',
    'marketplace.partnerTierPlatinum': 'شريك بلاتيني معتمد',
    'marketplace.partnerTierGold': 'شريك ذهبي',
    'marketplace.partnerTierSilver': 'شريك فضي',

    // Inventory & Stock
    'stock.title': 'إدارة المخزون وقطع الغيار',
    'stock.addPart': 'إضافة قطعة جديدة',
    'stock.search': 'بحث في المخزون...',
    'stock.allCategories': 'كل الفئات',
    'stock.allBrands': 'كل الماركات',
    'stock.oemRef': 'مرجع OEM',
    'stock.barcode': 'الباركود',
    'stock.name': 'اسم القطعة',
    'stock.brand': 'الماركة',
    'stock.category': 'الفئة',
    'stock.stock': 'الكمية',
    'stock.purchasePrice': 'سعر الشراء',
    'stock.retailPrice': 'سعر التجزئة',
    'stock.wholesalePrice': 'سعر الجملة',
    'stock.actions': 'إجراءات',
    'stock.edit': 'تعديل',
    'stock.delete': 'حذف',
    'stock.printBarcode': 'طباعة باركود',
    'stock.publishToMarketplace': 'نشر في السوق',
    'stock.publishedBadge': 'منشور في السوق',
    'stock.unpublishedBadge': 'مخزن محلي فقط',
    'stock.lowStock': 'مخزون منخفض',
    'stock.outOfStock': 'نفذت الكمية',
    'stock.shelfLocation': 'الرف / المكان',
    'stock.models': 'السيارات المتوافقة',
    'stock.referencesCount': 'مراجع',
    'stock.subtitle': 'الكتالوج الشامل لقطع الغيار، مراجع OEM، الباركود وتحديد أماكن الرفوف',
    'stock.exportCsv': 'تصدير CSV / Excel',
    'stock.exportCsvTitle': 'تصدير المخزون كملف إكسل متوافق',
    'stock.newPartBtn': 'قطعة غيار جديدة',
    'stock.filterSearchPlaceholder': 'الاسم، مرجع OEM، الباركود...',
    'stock.allCategoriesOption': 'جميع الفئات',
    'stock.allBrandsOption': 'جميع الماركات (Bosch, Valeo...)',
    'stock.allStockLevels': 'جميع مستويات المخزون',
    'stock.lowStockOnly': '⚠️ المخزون المنخفض / الحرج فقط',
    'stock.availableOnly': '✅ المتوفر في المخزن فقط',
    'stock.thDesignation': 'البيان ومرجع OEM',
    'stock.thCategoryBrand': 'الفئة والماركة',
    'stock.thCompatibility': 'توافق المركبات',
    'stock.thStockShelf': 'المخزون والرف',
    'stock.thPurchasePrice': 'سعر الشراء',
    'stock.thRetailPrice': 'سعر بيع التجزئة',
    'stock.thMarketplace': 'السوق الإقليمي',
    'stock.thActions': 'إجراءات',
    'stock.noPartsFound': 'لا توجد قطع غيار مطابقة للبحث.',
    'stock.unit': 'وحدة',
    'stock.noShelf': 'بدون رف',
    'stock.wholesaleShort': 'الجملة:',
    'stock.syncing': 'جاري المزامنة...',
    'stock.published': 'منشور',
    'stock.publish': 'نشر',
    'stock.printBarcodeTooltip': 'طباعة ملصق الباركود',
    'stock.editTooltip': 'تعديل',
    'stock.deleteTooltip': 'حذف',
    'stock.deleteConfirm': 'هل أنت متأكد من رغبتك في حذف',

    // POS & Sales
    'pos.title': 'نقطة البيع والصندوق (POS)',
    'pos.cart': 'سلة المبيعات الحالية',
    'pos.selectCustomer': 'اختيار العميل / الزبون',
    'pos.standardCustomer': 'زبون عادي (مباشر)',
    'pos.subtotal': 'المجموع الفرعي',
    'pos.discount': 'التخفيض',
    'pos.total': 'المجموع النهائي الواجب دفعه',
    'pos.paidAmount': 'المبلغ المدفوع',
    'pos.remainingDebt': 'المبلغ المتبقي (دين / كريدي)',
    'pos.paymentCash': 'نقداً (سيولة)',
    'pos.paymentCheck': 'شيك بنكي',
    'pos.paymentCcp': 'حوالة بريدية CCP',
    'pos.paymentCredit': 'على الحساب (دين)',
    'pos.validateSale': 'تأكيد وطباعة وصل البيع',
    'pos.clearCart': 'تفريغ السلة',
    'pos.emptyCart': 'السلة فارغة، اختر قطعاً من القائمة',
    'pos.scanBarcodePlaceholder': 'امسح الباركود أو ابحث عن القطعة هنا...',
    'pos.barcodeScannerTitle': 'التعرف السريع والبيع بالباركود',
    'pos.barcodeScannerSub': 'ماسح ضوئي بالليزر أو الكاميرا مع إضافة تلقائية للسلة',
    'pos.walkInCustomer': 'زبون عابر (شباك / نقدي)',
    'pos.itemsCount': 'عناصر',
    'pos.clearCartBtn': 'تفريغ',
    'pos.customerLabel': 'العميل',
    'pos.cartEmptyMessage': 'السلة فارغة. انقر على قطعة أو امسح الباركود الخاص بها.',
    'pos.unitPriceShort': 'س.و:',
    'pos.globalDiscount': 'تخفيض شامل',
    'pos.amountGiven': 'المبلغ المسلم',
    'pos.netToPay': 'الصافي للدفع:',
    'pos.dueDebt': 'الباقي للدفع (دين/كريدي):',
    'pos.changeDue': 'الصرف المتبقي للإرجاع:',
    'pos.checkoutBtn': 'تأكيد وقبض المبيعة',
    'pos.invoiceCreatedSuccess': 'تم تأكيد المبيعة بنجاح !',
    'pos.printPdfBtn': 'طباعة PDF',
    'pos.searchPlaceholder': 'اسم القطعة، مرجع OEM، الباركود...',
    'pos.allCategories': 'كل الفئات',
    'pos.allBrands': 'كل الماركات',
    'pos.quickScanCamera': 'مسح بالكاميرا',
    'pos.priceRetail': 'تجزئة',
    'pos.priceWholesale': 'جملة',
    'pos.shelf': 'الرف',

    // Sales History
    'salesHistory.title': 'سجل فواتير المبيعات وسندات التسليم',
    'salesHistory.subtitle': 'استعراض المبيعات المنجزة، التصدير إلى PDF، تسديد الديون وإدارة المرتجعات',
    'salesHistory.searchPlaceholder': 'رقم الفاتورة، اسم العميل، القطعة...',
    'salesHistory.allStatuses': 'جميع الحالات',
    'salesHistory.paidStatus': '✅ مدفوعة بالكامل',
    'salesHistory.partialStatus': '⚠️ مدفوعة جزئياً (عربون)',
    'salesHistory.creditStatus': '❌ دين كامل (على الحساب)',
    'salesHistory.thInvoiceDate': 'رقم الفاتورة والتاريخ',
    'salesHistory.thCustomer': 'العميل',
    'salesHistory.thItems': 'القطع والمواد',
    'salesHistory.thTotal': 'المبلغ الإجمالي',
    'salesHistory.thPaid': 'المدفوع',
    'salesHistory.thRemaining': 'الباقي (دين)',
    'salesHistory.thStatus': 'الحالة',
    'salesHistory.thActions': 'إجراءات',
    'salesHistory.noSales': 'لا توجد فواتير مبيعات مسجلة.',
    'salesHistory.settleDebt': 'تسديد دفعة',
    'salesHistory.processReturn': 'إرجاع قطع',
    'salesHistory.printInvoice': 'طباعة الفاتورة',
    'salesHistory.viewDetails': 'عرض التفاصيل',

    // Common
    'common.save': 'حفظ',
    'common.cancel': 'إلغاء',
    'common.confirm': 'تأكيد',
    'common.delete': 'حذف',
    'common.close': 'إغلاق',
    'common.loading': 'جاري التحميل...',
    'common.all': 'الكل',
    'common.yes': 'نعم',
    'common.no': 'لا',
    'common.da': 'د.ج',
    'common.details': 'تفاصيل',
    'common.status': 'الحالة',
    'common.date': 'التاريخ',
    'common.total': 'الإجمالي',
    'common.qty': 'الكمية',
    'common.price': 'السعر',
    'common.success': 'تم بنجاح',
    'common.error': 'حدث خطأ',
  },
  fr: {
    // Sidebar
    'sidebar.dashboard': 'Tableau de bord',
    'sidebar.pos': 'Caisse & Vente (POS)',
    'sidebar.stock': 'Stock & Pièces Auto',
    'sidebar.marketplace': 'Marché Régional & Bourse',
    'sidebar.categories': 'Catégories & Marques',
    'sidebar.sales': 'Factures & Ventes',
    'sidebar.purchases': 'Achats & Fournisseurs',
    'sidebar.customers': 'Clients & Crédits',
    'sidebar.suppliers': 'Fournisseurs',
    'sidebar.cash': 'Caisse & Dépenses',
    'sidebar.movements': 'Mouvements de Stock',
    'sidebar.barcodes': 'Impression Code-Barres',
    'sidebar.reports': 'Rapports & Stats',
    'sidebar.mechanics': 'Réseau Mécaniciens (58 Wilayas)',
    'sidebar.mechanic_dashboard': 'Atelier & Ordres de Réparation',
    'sidebar.settings': 'Paramètres & Sync',
    'sidebar.mainMenu': 'MENU PRINCIPAL',
    'sidebar.menuPrincipal': 'MENU PRINCIPAL',
    'sidebar.currency': 'Devise',
    'sidebar.currencyLabel': 'Devise / العملة',
    'sidebar.user': 'Utilisateur',
    'sidebar.connected': 'Admin • Connecté',
    'sidebar.online': 'En Ligne',
    'sidebar.badgeSale': 'Vente',
    'sidebar.badgeBourse': 'Bourse',
    'sidebar.badgeWorkshop': 'Atelier',

    // Periods
    'period.today': "Aujourd'hui",
    'period.week': 'Cette Semaine',
    'period.month': 'Ce Mois',

    // Navbar
    'navbar.searchPlaceholder': 'Rechercher par pièce, réf OEM ou code-barres...',
    'navbar.camera': 'Scanner Caméra',
    'navbar.alerts': 'Alertes Stock',
    'navbar.cash': 'Caisse',
    'navbar.baseSync': 'Base Sync',
    'navbar.logout': 'Se déconnecter',
    'navbar.superAdmin': 'SaaS HQ',
    'navbar.subscription': 'Abonnement',
    'navbar.lightMode': 'Mode clair',
    'navbar.darkMode': 'Mode sombre',
    'navbar.profile': 'Mon Profil',
    'navbar.enterKey': 'ENTRÉE',

    // Auth
    'auth.title': 'Garage Manager DZ',
    'auth.subtitle': 'Gestion Professionnelle de Magasin de Pièces Auto et Bourse Régionale',
    'auth.loginTab': 'Se Connecter',
    'auth.registerTab': 'Créer ma Boutique (7 Jours Gratuits)',
    'auth.plansTab': 'Tarifs & Formules',
    'auth.email': 'Adresse Email',
    'auth.password': 'Mot de passe',
    'auth.storeName': 'Nom de votre Boutique / Magasin',
    'auth.ownerName': 'Nom du Gérant / Propriétaire',
    'auth.phone': 'Numéro de Téléphone (ex: 0550...)',
    'auth.wilaya': 'Wilaya',
    'auth.loginBtn': 'Se Connecter',
    'auth.registerBtn': 'Valider et Créer ma Boutique',
    'auth.baridiMobTitle': 'Paiement via BaridiMob (RIP)',
    'auth.ccpRip': 'RIP BaridiMob',
    'auth.copyRip': 'Copier le RIP',
    'auth.copied': 'Copié !',
    'auth.choosePlan': 'Choisir cette formule',
    'auth.selectedPlan': 'Formule sélectionnée',
    'auth.freeTrialBadge': '7 Jours Essai Gratuit',
    'auth.forgotPassword': 'Mot de passe oublié ?',
    'auth.resetPassword': 'Réinitialiser le mot de passe',
    'auth.guestBuyerBtn': 'Accès Acheteur Gratuit (Marketplace)',
    'auth.guestBuyerBadge': 'Gratuit pour acheteurs',
    'auth.or': 'OU',
    'auth.currencyTitle': 'Choisissez votre Devise de Paiement',
    'auth.receiptUpload': 'Téléverser le reçu de paiement',
    'auth.receiptUploadHint': 'Cliquez pour choisir la capture BaridiMob ou USDT',
    'auth.whatsappValidate': 'Valider mon abonnement via WhatsApp',
    'auth.expiredTitle': 'Abonnement Expiré',
    'auth.expiredSubtitle': 'Renouvelez votre formule pour débloquer votre accès complet immédiatement',
    'auth.renewNow': 'Renouveler l\'abonnement maintenant',
    'auth.euroPayment': 'Paiement en Euro (€) • Wise / Paysera / Carte',
    'auth.euroPaymentDesc': 'Pour s\'abonner en Euro, veuillez contacter directement notre équipe via WhatsApp pour recevoir nos coordonnées bancaires Wise / Paysera.',
    'auth.subscribeWhatsapp': 'S\'abonner via WhatsApp',
    'auth.logoutChangeAccount': 'Se déconnecter / Changer de compte',
    'auth.choose': 'Choisir',
    'auth.selected': 'Sélectionné',
    'auth.planSelected': 'Formule Sélectionnée',
    'auth.chooseThisPlan': 'Choisir cette formule',
    'auth.bestOffer': 'Meilleure Offre',
    'auth.month': 'mois',
    'auth.perMonth': '/mois',
    'auth.equivalent': '/ mois équivalent',
    'auth.createStoreTitle': 'Créer votre Boutique SaaS',
    'auth.createStoreBtn': 'Créer ma Boutique & Activer mes 7 Jours Gratuits',
    'auth.creatingStore': 'Création de la boutique en cours...',
    'auth.orDirectPayment': 'Ou Activer / Payer Votre Abonnement Immédiatement via Reçu & WhatsApp',
    'auth.supportWhatsapp': 'Support WhatsApp',
    'auth.chooseCurrency': '1. Choisissez votre Devise de Paiement',
    'auth.ripLabel': 'N° RIP BaridiMob / CCP (Algérie)',
    'auth.copyRipBtn': 'Copier RIP',
    'auth.copiedRipBtn': 'Copié !',
    'auth.uploadReceipt': 'Téléverser la capture du reçu de paiement *',
    'auth.uploadReceiptHint': 'Cliquez pour choisir l\'image ou le reçu (PNG, JPG, PDF)',
    'auth.maxSize10MB': 'Max 10 Mo',
    'auth.readyToSend': 'Prêt à être envoyé',
    'auth.validatePlanWhatsapp': 'Valider mon Abonnement via WhatsApp',
    'auth.usdtWalletLabel': 'Adresse Wallet USDT (Réseau TRC20)',
    'auth.copyWallet': 'Copier Wallet',
    'auth.copiedWallet': 'Copié !',
    'auth.uploadUsdtProof': 'Téléverser la capture de transaction USDT *',
    'auth.uploadUsdtProofHint': 'Cliquez pour choisir la capture (PNG, JPG, PDF)',
    'auth.storeLabel': 'Magasin :',
    'auth.managerLabel': 'Gérant :',
    'auth.oldPlanLabel': 'Ancienne Formule :',
    'auth.pricingTitle': 'Tarifs & Formules d\'Abonnement',
    'auth.freeTrialFullAccess': '7 Jours d\'Essai Gratuit Inclus pour toute Inscription (Accès Complet)',
    'auth.choosePlanForStore': 'Choisissez la formule adaptée à votre Magasin',
    'auth.allPlansInclude': 'Tous nos abonnements incluent un accès illimité : Caisse POS, Gestion de Stock, Codes-Barres, Factures PDF & Support WhatsApp.',
    'auth.selectedPlanLabel': 'Formule choisie :',
    'auth.storeNameLabel': 'Nom du Magasin / Société *',
    'auth.ownerNameLabel': 'Nom du Gérant *',
    'auth.phoneLabel': 'Téléphone *',
    'auth.emailLabel': 'Adresse Email *',
    'auth.passwordLabel': 'Mot de passe *',
    'auth.passwordMinLength': 'Mot de passe (min. 6 caractères) *',
    'auth.freeTrial7Days': 'Essai Gratuit 7 Jours Inclus',
    'auth.freeTrialNoCard': 'Accès immédiat à toutes les fonctionnalités sans carte bancaire ni reçu',
    'auth.freeTrialEnjoy': 'Profitez de 7 jours d\'essai gratuit sur la formule. Vous pourrez procéder au paiement et téléverser votre reçu ultérieurement directement depuis votre tableau de bord.',
    'auth.signInBtn': 'Se connecter',
    'auth.signingIn': 'Connexion en cours...',
    'auth.guestBuyerDesc': 'Consulter les pièces auto au détail sur le Marketplace sans inscription',
    'auth.newStoreDiscoverPlans': 'Nouveau magasin ? Découvrir les Tarifs & Abonnements',
    'auth.resetPasswordTitle': 'Réinitialiser votre mot de passe',
    'auth.resetPasswordDesc': 'Saisissez votre email et nous vous enverrons un lien de réinitialisation.',
    'auth.sendResetLink': 'Envoyer le lien de réinitialisation',
    'auth.sendingResetLink': 'Envoi en cours...',
    'auth.backToLogin': '← Retour à la connexion',
    'auth.superAdminLink': 'Accès Super Admin (Gestion des Abonnements)',
    'auth.superAdminHint': 'Accès Super Admin : Veuillez saisir votre adresse email et votre mot de passe d\'administration.',
    'auth.fillRequiredFields': 'Veuillez remplir tous les champs obligatoires.',
    'auth.passwordTooShort': 'Le mot de passe doit contenir au moins 6 caractères.',
    'auth.storeCreatedSuccess': 'Boutique créée avec succès ! Bienvenue sur Garage Manager DZ.',
    'auth.uploadReceiptError': 'Veuillez téléverser la capture de votre reçu (BaridiMob / USDT) pour validation.',
    'auth.receiptSavedSuccess': 'Reçu enregistré ! Demande en cours de vérification par l\'administrateur.',
    'auth.sendError': 'Erreur lors de l\'envoi :',

    // Dashboard
    'dashboard.title': 'Tableau de Bord & Statistiques',
    'dashboard.subtitle': 'Statistiques globales de vente, achats, marge et alertes stock en Algérie (DZD)',
    'dashboard.revenue': 'Chiffre d\'Affaires',
    'dashboard.registeredInvoices': 'factures enregistrées',
    'dashboard.grossMargin': 'Marge Brute',
    'dashboard.estimatedProfit': 'Bénéfice net estimé',
    'dashboard.references': 'références',
    'dashboard.viewLowStock': 'Voir les articles à réapprovisionner',
    'dashboard.customerDebts': 'Créances Clients',
    'dashboard.manageCustomerCredits': 'Gestion des crédits garagistes',
    'dashboard.quickActions': 'Actions Rapides Comptoir',
    'dashboard.quickActionsSub': 'Raccourcis vers les opérations quotidiennes',
    'dashboard.newSale': 'Nouvelle Vente (POS)',
    'dashboard.addPart': 'Ajouter une Pièce',
    'dashboard.cashManagement': 'Gestion Caisse',
    'dashboard.topSellingTitle': 'Top 5 - Pièces Auto Plus Vendues',
    'dashboard.topSellingSub': 'Classement par volume de vente',
    'dashboard.noSalesData': 'Aucune donnée de vente disponible',
    'dashboard.criticalStock': 'Articles en Stock Critique',
    'dashboard.criticalStockSub': 'Quantité inférieure au seuil d\'alerte',
    'dashboard.allStockHealthy': 'Excellent ! Tous les stocks sont au-dessus des seuils d\'alerte.',
    'dashboard.shelf': 'Rayon',
    'dashboard.remaining': 'Reste',
    'dashboard.min': 'min',
    'dashboard.todaySales': 'Ventes du Jour',
    'dashboard.monthlyRevenue': 'Chiffre d\'Affaires du Mois',
    'dashboard.netMargin': 'Marge Nette',
    'dashboard.totalParts': 'Total Pièces',
    'dashboard.lowStockAlerts': 'Alertes Stock Bas',
    'dashboard.recentSales': 'Dernières Ventes',
    'dashboard.topProducts': 'Top Pièces Vendues',
    'dashboard.newPurchase': 'Nouvel Achat',
    'dashboard.noSalesYet': 'Aucune vente enregistrée pour le moment',

    // Marketplace
    'marketplace.title': 'Bourse & Hubs Pièces Auto',
    'marketplace.subtitle': 'Marché B2B Régional & Hubs Grossistes (DZ / MA / TN / LY / EG)',
    'marketplace.tagline': 'Consultez, commandez et négociez en direct avec les importateurs officiels et grossistes des grands hubs.',
    'marketplace.myOrders': 'Mes Commandes Marketplace',
    'marketplace.cart': 'Panier Bourse',
    'marketplace.searchPlaceholder': 'Rechercher par Réf OEM, Nom de pièce, Marque, Modèle...',
    'marketplace.aiScanBtn': 'Scan Photo IA',
    'marketplace.aiScanTitle': 'Scanner et identifier la pièce par Intelligence Artificielle',
    'marketplace.allCountries': 'Tous les Pays (Maghreb & Égypte)',
    'marketplace.countryFilter': 'Filtrer par Pays',
    'marketplace.allHubs': 'Tous les Hubs Régionaux',
    'marketplace.allCategories': 'Toutes Catégories',
    'marketplace.tabAll': 'Toutes les Offres',
    'marketplace.tabRetail': 'Marché Détail (Magasins)',
    'marketplace.tabWholesale': 'Bourse Gros & Importateurs (B2B)',
    'marketplace.viewRetail': 'Vue Détail',
    'marketplace.viewWholesale': 'Vue Gros & Import',
    'marketplace.importerBadge': 'Importateur / Grossiste',
    'marketplace.partnerBadge': 'Marque Partenaire Officielle',
    'marketplace.inStock': 'En Stock',
    'marketplace.onOrder': 'Sur Commande',
    'marketplace.addToCart': 'Ajouter au Panier & Commander',
    'marketplace.callDirect': 'Appeler',
    'marketplace.negotiateWhatsApp': 'WhatsApp',
    'marketplace.unpublish': 'Retirer',
    'marketplace.publish': 'Publier',
    'marketplace.publishSuccess': 'Pièce publiée sur la marketplace avec succès',
    'marketplace.unpublishSuccess': 'Pièce retirée de la marketplace',
    'marketplace.noPartsFound': 'Aucune pièce trouvée',
    'marketplace.noPartsFoundHint': 'Modifiez votre recherche ou utilisez la recherche par photo IA',
    'marketplace.launchAiSearch': 'Lancer la recherche par photo IA',
    'marketplace.activeFilter': 'Filtre actif :',
    'marketplace.clearFilter': 'Effacer la recherche',
    'marketplace.partnerBrandsTitle': 'Marques & Fournisseurs Partenaires Officiels',
    'marketplace.partnerBrandsSubtitle': 'Fabricants et distributeurs agréés avec présence officielle sur le marché',
    'marketplace.officialPartners': 'Partenaires Officiels',
    'marketplace.viewPartnerProducts': 'Voir les produits du partenaire',
    'marketplace.contactPartner': 'Contacter le partenaire',
    'marketplace.partnerTierPlatinum': 'Partenaire Platine Officiel',
    'marketplace.partnerTierGold': 'Partenaire Or',
    'marketplace.partnerTierSilver': 'Partenaire Argent',

    // Inventory & Stock
    'stock.title': 'Gestion du Stock & Pièces Auto',
    'stock.addPart': 'Ajouter une Pièce',
    'stock.search': 'Rechercher dans le stock...',
    'stock.allCategories': 'Toutes catégories',
    'stock.allBrands': 'Toutes marques',
    'stock.oemRef': 'Réf OEM',
    'stock.barcode': 'Code-barres',
    'stock.name': 'Désignation',
    'stock.brand': 'Marque',
    'stock.category': 'Catégorie',
    'stock.stock': 'Quantité',
    'stock.purchasePrice': 'Prix Achat',
    'stock.retailPrice': 'Prix Détail',
    'stock.wholesalePrice': 'Prix Gros',
    'stock.actions': 'Actions',
    'stock.edit': 'Modifier',
    'stock.delete': 'Supprimer',
    'stock.printBarcode': 'Code-barres',
    'stock.publishToMarketplace': 'Publier sur Marché',
    'stock.publishedBadge': 'Sur le Marché',
    'stock.unpublishedBadge': 'Stock Local',
    'stock.lowStock': 'Stock Bas',
    'stock.outOfStock': 'Rupture',
    'stock.shelfLocation': 'Rayon / Emplacement',
    'stock.models': 'Véhicules Compatibles',
    'stock.referencesCount': 'références',
    'stock.subtitle': 'Catalogue complet des pièces auto, références OEM, codes-barres et emplacements rayons',
    'stock.exportCsv': 'Exporter CSV/Excel',
    'stock.exportCsvTitle': 'Exporter l\'inventaire en CSV / Excel (Compatible Excel & Calc)',
    'stock.newPartBtn': 'Nouvelle Pièce Auto',
    'stock.filterSearchPlaceholder': 'Nom, Ref OEM, Code-barres...',
    'stock.allCategoriesOption': 'Toutes les Catégories',
    'stock.allBrandsOption': 'Toutes les Marques (Bosch, Valeo...)',
    'stock.allStockLevels': 'Tous les niveaux de stock',
    'stock.lowStockOnly': '⚠️ Stock Bas / Critiques Uniquement',
    'stock.availableOnly': '✅ En Stock Uniquement',
    'stock.thDesignation': 'Désignation & Ref OEM',
    'stock.thCategoryBrand': 'Catégorie & Marque',
    'stock.thCompatibility': 'Compatibilité Véhicules',
    'stock.thStockShelf': 'Stock & Rayon',
    'stock.thPurchasePrice': 'Prix Achat',
    'stock.thRetailPrice': 'Prix Vente Détail',
    'stock.thMarketplace': 'Marché Régional',
    'stock.thActions': 'Actions',
    'stock.noPartsFound': 'Aucune pièce auto ne correspond à votre recherche.',
    'stock.unit': 'U',
    'stock.noShelf': 'Sans rayon',
    'stock.wholesaleShort': 'Gros:',
    'stock.syncing': 'En cours...',
    'stock.published': 'Publié',
    'stock.publish': 'Publier',
    'stock.printBarcodeTooltip': 'Imprimer Étiquette Code-barres',
    'stock.editTooltip': 'Modifier',
    'stock.deleteTooltip': 'Supprimer',
    'stock.deleteConfirm': 'Voulez-vous vraiment supprimer',

    // POS & Sales
    'pos.title': 'Caisse & Point de Vente (POS)',
    'pos.cart': 'Panier de vente',
    'pos.selectCustomer': 'Sélectionner un Client',
    'pos.standardCustomer': 'Client Comptoir (Standard)',
    'pos.subtotal': 'Sous-total',
    'pos.discount': 'Remise',
    'pos.total': 'Total Net à Payer',
    'pos.paidAmount': 'Montant Versé',
    'pos.remainingDebt': 'Crédit Restant',
    'pos.paymentCash': 'Espèces',
    'pos.paymentCheck': 'Chèque',
    'pos.paymentCcp': 'Virement CCP',
    'pos.paymentCredit': 'Crédit Client',
    'pos.validateSale': 'Valider & Imprimer Facture',
    'pos.clearCart': 'Vider le Panier',
    'pos.emptyCart': 'Le panier est vide, ajoutez des pièces',
    'pos.scanBarcodePlaceholder': 'Scanner le code-barres ou rechercher ici...',
    'pos.barcodeScannerTitle': 'Identification Rapide & Vente par Code-barres',
    'pos.barcodeScannerSub': 'Douchette laser USB ou Caméra avec ajout automatique au panier',
    'pos.walkInCustomer': 'Client Passager (Comptoir / Espèces)',
    'pos.itemsCount': 'articles',
    'pos.clearCartBtn': 'Vider',
    'pos.customerLabel': 'Client',
    'pos.cartEmptyMessage': 'Le panier est vide. Cliquez sur une pièce ou scannez son code-barres.',
    'pos.unitPriceShort': 'P.U:',
    'pos.globalDiscount': 'Remise Globale',
    'pos.amountGiven': 'Montant Versé',
    'pos.netToPay': 'NET À PAYER:',
    'pos.dueDebt': 'Reste à Payer (Dette/Crédit):',
    'pos.changeDue': 'Monnaie à Rendre:',
    'pos.checkoutBtn': 'Valider & Encaisser la Vente',
    'pos.invoiceCreatedSuccess': 'Vente validée avec succès !',
    'pos.printPdfBtn': 'Imprimer PDF',
    'pos.searchPlaceholder': 'Désignation, Réf OEM, Code-barres...',
    'pos.allCategories': 'Toutes les catégories',
    'pos.allBrands': 'Toutes les marques',
    'pos.quickScanCamera': 'Scanner Caméra',
    'pos.priceRetail': 'Détail',
    'pos.priceWholesale': 'Gros',
    'pos.shelf': 'Rayon',

    // Sales History
    'salesHistory.title': 'Historique des Factures de Vente & Bons de Livraison',
    'salesHistory.subtitle': 'Consultez les ventes effectuées, exportez en PDF, réglez les crédits et gérez les retours',
    'salesHistory.searchPlaceholder': 'N° Facture, Nom Client, Pièce...',
    'salesHistory.allStatuses': 'Tous les Statuts',
    'salesHistory.paidStatus': '✅ Entièrement Payées',
    'salesHistory.partialStatus': '⚠️ Partiellement Payées (Acompte)',
    'salesHistory.creditStatus': '❌ Crédit Total',
    'salesHistory.thInvoiceDate': 'N° Facture & Date',
    'salesHistory.thCustomer': 'Client',
    'salesHistory.thItems': 'Articles',
    'salesHistory.thTotal': 'Montant Total',
    'salesHistory.thPaid': 'Versé',
    'salesHistory.thRemaining': 'Reste (Crédit)',
    'salesHistory.thStatus': 'Statut',
    'salesHistory.thActions': 'Actions',
    'salesHistory.noSales': 'Aucune vente enregistrée pour le moment.',
    'salesHistory.settleDebt': 'Régler Crédit',
    'salesHistory.processReturn': 'Retour Pièce',
    'salesHistory.printInvoice': 'Imprimer PDF',
    'salesHistory.viewDetails': 'Voir Détails',

    // Common
    'common.save': 'Enregistrer',
    'common.cancel': 'Annuler',
    'common.confirm': 'Confirmer',
    'common.delete': 'Supprimer',
    'common.close': 'Fermer',
    'common.loading': 'Chargement...',
    'common.all': 'Tous',
    'common.yes': 'Oui',
    'common.no': 'Non',
    'common.da': 'DA',
    'common.details': 'Détails',
    'common.status': 'Statut',
    'common.date': 'Date',
    'common.total': 'Total',
    'common.qty': 'Qté',
    'common.price': 'Prix',
    'common.success': 'Succès',
    'common.error': 'Erreur',
  },
  en: {
    // Sidebar
    'sidebar.dashboard': 'Dashboard',
    'sidebar.pos': 'POS & Sales',
    'sidebar.stock': 'Stock & Auto Parts',
    'sidebar.marketplace': 'Regional Marketplace',
    'sidebar.categories': 'Categories & Brands',
    'sidebar.sales': 'Invoices & Sales',
    'sidebar.purchases': 'Purchases & Suppliers',
    'sidebar.customers': 'Customers & Debts',
    'sidebar.suppliers': 'Suppliers',
    'sidebar.cash': 'Cash & Expenses',
    'sidebar.movements': 'Stock Movements',
    'sidebar.barcodes': 'Barcode Labels',
    'sidebar.reports': 'Reports & Stats',
    'sidebar.mechanics': 'Mechanics Network (58 Wilayas)',
    'sidebar.mechanic_dashboard': 'Workshop & Job Cards',
    'sidebar.settings': 'Settings & Sync',
    'sidebar.mainMenu': 'MAIN MENU',
    'sidebar.menuPrincipal': 'MAIN MENU',
    'sidebar.currency': 'Currency',
    'sidebar.currencyLabel': 'Currency / Devise',
    'sidebar.user': 'User',
    'sidebar.connected': 'Admin • Connected',
    'sidebar.online': 'Online',
    'sidebar.badgeSale': 'Sale',
    'sidebar.badgeBourse': 'Bourse',
    'sidebar.badgeWorkshop': 'Workshop',

    // Periods
    'period.today': 'Today',
    'period.week': 'This Week',
    'period.month': 'This Month',

    // Navbar
    'navbar.searchPlaceholder': 'Search by part, OEM ref or barcode...',
    'navbar.camera': 'Camera Scanner',
    'navbar.alerts': 'Stock Alerts',
    'navbar.cash': 'Cash Balance',
    'navbar.baseSync': 'Cloud Sync',
    'navbar.logout': 'Sign Out',
    'navbar.superAdmin': 'SaaS HQ',
    'navbar.subscription': 'Subscription',
    'navbar.lightMode': 'Light mode',
    'navbar.darkMode': 'Dark mode',
    'navbar.profile': 'My Profile',
    'navbar.enterKey': 'ENTER',

    // Auth
    'auth.title': 'Garage Manager DZ',
    'auth.subtitle': 'Professional Auto Parts Store Management & Regional B2B Marketplace',
    'auth.loginTab': 'Sign In',
    'auth.registerTab': 'Create Store (7 Days Free)',
    'auth.plansTab': 'Pricing & Plans',
    'auth.email': 'Email Address',
    'auth.password': 'Password',
    'auth.storeName': 'Store / Business Name',
    'auth.ownerName': 'Owner / Manager Name',
    'auth.phone': 'Phone Number (e.g. +213...)',
    'auth.wilaya': 'Wilaya / City',
    'auth.loginBtn': 'Sign In to Store',
    'auth.registerBtn': 'Confirm & Create My Store',
    'auth.baridiMobTitle': 'Payment via BaridiMob (RIP)',
    'auth.ccpRip': 'BaridiMob RIP Number',
    'auth.copyRip': 'Copy RIP',
    'auth.copied': 'Copied!',
    'auth.choosePlan': 'Choose This Plan',
    'auth.selectedPlan': 'Selected Plan',
    'auth.freeTrialBadge': '7 Days Free Trial',
    'auth.forgotPassword': 'Forgot password?',
    'auth.resetPassword': 'Reset Password',
    'auth.guestBuyerBtn': 'Free Buyer / Garage Access',
    'auth.guestBuyerBadge': 'Free for buyers',
    'auth.or': 'OR',
    'auth.currencyTitle': 'Choose Payment Currency',
    'auth.receiptUpload': 'Upload Payment Receipt',
    'auth.receiptUploadHint': 'Click to upload BaridiMob or USDT screenshot',
    'auth.whatsappValidate': 'Validate subscription on WhatsApp',
    'auth.expiredTitle': 'Subscription Expired',
    'auth.expiredSubtitle': 'Please renew your plan to restore full instant access to your store and marketplace',
    'auth.renewNow': 'Renew Subscription Now',
    'auth.euroPayment': 'Payment in Euro (€) • Wise / Paysera / Card',
    'auth.euroPaymentDesc': 'To subscribe in Euro, please contact our team directly via WhatsApp to receive Wise / Paysera banking details.',
    'auth.subscribeWhatsapp': 'Subscribe via WhatsApp',
    'auth.logoutChangeAccount': 'Log Out / Switch Account',
    'auth.choose': 'Choose',
    'auth.selected': 'Selected',
    'auth.planSelected': 'Plan Selected',
    'auth.chooseThisPlan': 'Choose this plan',
    'auth.bestOffer': 'Best Value',
    'auth.month': 'month',
    'auth.perMonth': '/month',
    'auth.equivalent': '/ month equivalent',
    'auth.createStoreTitle': 'Create your Cloud SaaS Store',
    'auth.createStoreBtn': 'Create my Store & Activate 7 Free Days',
    'auth.creatingStore': 'Creating store...',
    'auth.orDirectPayment': 'Or Activate / Pay Your Subscription Immediately via Receipt & WhatsApp',
    'auth.supportWhatsapp': 'WhatsApp Support',
    'auth.chooseCurrency': '1. Choose your Payment Currency',
    'auth.ripLabel': 'BaridiMob / CCP RIP No. (Algeria)',
    'auth.copyRipBtn': 'Copy RIP',
    'auth.copiedRipBtn': 'Copied!',
    'auth.uploadReceipt': 'Upload Payment Receipt Screenshot *',
    'auth.uploadReceiptHint': 'Click to choose image or receipt (PNG, JPG, PDF)',
    'auth.maxSize10MB': 'Max 10 MB',
    'auth.readyToSend': 'Ready to send',
    'auth.validatePlanWhatsapp': 'Validate Subscription via WhatsApp',
    'auth.usdtWalletLabel': 'USDT Wallet Address (TRC20 Network)',
    'auth.copyWallet': 'Copy Wallet',
    'auth.copiedWallet': 'Copied!',
    'auth.uploadUsdtProof': 'Upload USDT Transaction Screenshot *',
    'auth.uploadUsdtProofHint': 'Click to choose transaction screenshot (PNG, JPG, PDF)',
    'auth.storeLabel': 'Store:',
    'auth.managerLabel': 'Manager:',
    'auth.oldPlanLabel': 'Previous Plan:',
    'auth.pricingTitle': 'Pricing & Subscription Plans',
    'auth.freeTrialFullAccess': '7 Days Free Trial Included for all Signups (Full Access)',
    'auth.choosePlanForStore': 'Choose the plan that fits your Auto Parts Store',
    'auth.allPlansInclude': 'All subscriptions include unlimited access: POS Register, Stock Management, Barcode Printing, PDF Invoices & WhatsApp Support.',
    'auth.selectedPlanLabel': 'Selected Plan:',
    'auth.storeNameLabel': 'Store / Business Name *',
    'auth.ownerNameLabel': 'Owner / Manager Name *',
    'auth.phoneLabel': 'Phone Number *',
    'auth.emailLabel': 'Email Address *',
    'auth.passwordLabel': 'Password *',
    'auth.passwordMinLength': 'Password (min. 6 characters) *',
    'auth.freeTrial7Days': '7 Days Free Trial Included',
    'auth.freeTrialNoCard': 'Instant access to all features with no credit card or receipt required',
    'auth.freeTrialEnjoy': 'Enjoy 7 days of full free trial on this plan. You can complete payment and upload your receipt later directly from your dashboard.',
    'auth.signInBtn': 'Sign In',
    'auth.signingIn': 'Signing in...',
    'auth.guestBuyerDesc': 'Browse retail auto parts on the regional Marketplace with no signup required',
    'auth.newStoreDiscoverPlans': 'New Store? Discover Pricing & Plans',
    'auth.resetPasswordTitle': 'Reset your password',
    'auth.resetPasswordDesc': 'Enter your email address and we will send you a password reset link.',
    'auth.sendResetLink': 'Send Password Reset Link',
    'auth.sendingResetLink': 'Sending...',
    'auth.backToLogin': '← Back to Sign In',
    'auth.superAdminLink': 'Super Admin Access (Subscription HQ)',
    'auth.superAdminHint': 'Super Admin Access: Please enter your administrator email and credentials.',
    'auth.fillRequiredFields': 'Please fill in all required fields.',
    'auth.passwordTooShort': 'Password must be at least 6 characters.',
    'auth.storeCreatedSuccess': 'Store created successfully! Welcome to Garage Manager DZ.',
    'auth.uploadReceiptError': 'Please upload your payment receipt (BaridiMob / USDT) for verification.',
    'auth.receiptSavedSuccess': 'Receipt saved! Request is being verified by platform administration.',
    'auth.sendError': 'Error sending request:',

    // Dashboard
    'dashboard.title': 'Dashboard & Overview',
    'dashboard.subtitle': 'Global sales, purchases, net margin and stock statistics in Algeria (DZD)',
    'dashboard.revenue': 'Revenue',
    'dashboard.registeredInvoices': 'registered invoices',
    'dashboard.grossMargin': 'Gross Margin',
    'dashboard.estimatedProfit': 'Estimated Net Profit',
    'dashboard.references': 'references',
    'dashboard.viewLowStock': 'View items to restock',
    'dashboard.customerDebts': 'Customer Debts',
    'dashboard.manageCustomerCredits': 'Manage customer credits',
    'dashboard.quickActions': 'Quick Counter Actions',
    'dashboard.quickActionsSub': 'Shortcuts to daily operations',
    'dashboard.newSale': 'New Sale (POS)',
    'dashboard.addPart': 'Add New Part',
    'dashboard.cashManagement': 'Cash Management',
    'dashboard.topSellingTitle': 'Top 5 - Best Selling Parts',
    'dashboard.topSellingSub': 'Ranked by sales volume',
    'dashboard.noSalesData': 'No sales data available',
    'dashboard.criticalStock': 'Critical Stock Items',
    'dashboard.criticalStockSub': 'Quantity below minimum alert threshold',
    'dashboard.allStockHealthy': 'Excellent! All stocks are above alert thresholds.',
    'dashboard.shelf': 'Shelf',
    'dashboard.remaining': 'Remaining',
    'dashboard.min': 'min',
    'dashboard.todaySales': 'Today Sales',
    'dashboard.monthlyRevenue': 'Monthly Revenue',
    'dashboard.netMargin': 'Net Margin',
    'dashboard.totalParts': 'Total Parts',
    'dashboard.lowStockAlerts': 'Low Stock Alerts',
    'dashboard.recentSales': 'Recent Sales',
    'dashboard.topProducts': 'Top Selling Parts',
    'dashboard.newPurchase': 'New Purchase Invoice',
    'dashboard.noSalesYet': 'No sales recorded yet',

    // Marketplace
    'marketplace.title': 'Auto Parts Marketplace & Regional Hubs',
    'marketplace.subtitle': 'B2B Regional Market & Wholesaler Hubs (DZ / MA / TN / LY / EG)',
    'marketplace.tagline': 'Browse, order, and negotiate directly with official importers and wholesalers across major hubs.',
    'marketplace.myOrders': 'My Marketplace Orders',
    'marketplace.cart': 'Marketplace Cart',
    'marketplace.searchPlaceholder': 'Search by OEM Ref, Part Name, Brand, Vehicle...',
    'marketplace.aiScanBtn': 'AI Visual Scan',
    'marketplace.aiScanTitle': 'Scan and identify parts using Gemini Vision AI',
    'marketplace.allCountries': 'All Countries (North Africa & Egypt)',
    'marketplace.countryFilter': 'Filter by Country',
    'marketplace.allHubs': 'All Regional Hubs',
    'marketplace.allCategories': 'All Categories',
    'marketplace.tabAll': 'All Listings',
    'marketplace.tabRetail': 'Retail Market (Shops)',
    'marketplace.tabWholesale': 'Wholesale & Importers (B2B)',
    'marketplace.viewRetail': 'Retail View',
    'marketplace.viewWholesale': 'Wholesale View',
    'marketplace.importerBadge': 'Official Importer / Wholesaler',
    'marketplace.partnerBadge': 'Official Partner Brand',
    'marketplace.inStock': 'In Stock',
    'marketplace.onOrder': 'On Order',
    'marketplace.addToCart': 'Add to Cart & Order',
    'marketplace.callDirect': 'Call',
    'marketplace.negotiateWhatsApp': 'WhatsApp',
    'marketplace.unpublish': 'Unpublish',
    'marketplace.publish': 'Publish',
    'marketplace.publishSuccess': 'Part published to marketplace successfully',
    'marketplace.unpublishSuccess': 'Part unpublished from marketplace',
    'marketplace.noPartsFound': 'No parts found',
    'marketplace.noPartsFoundHint': 'Try modifying your search query or use AI visual photo search',
    'marketplace.launchAiSearch': 'Launch AI Photo Search',
    'marketplace.activeFilter': 'Active filter:',
    'marketplace.clearFilter': 'Clear search',
    'marketplace.partnerBrandsTitle': 'Official Partner Brands & Suppliers',
    'marketplace.partnerBrandsSubtitle': 'Certified manufacturers and distributors with official presence',
    'marketplace.officialPartners': 'Official Partners',
    'marketplace.viewPartnerProducts': 'View Partner Products',
    'marketplace.contactPartner': 'Contact Partner',
    'marketplace.partnerTierPlatinum': 'Platinum Official Partner',
    'marketplace.partnerTierGold': 'Gold Partner',
    'marketplace.partnerTierSilver': 'Silver Partner',

    // Inventory & Stock
    'stock.title': 'Inventory & Stock Management',
    'stock.addPart': 'Add New Part',
    'stock.search': 'Search stock...',
    'stock.allCategories': 'All Categories',
    'stock.allBrands': 'All Brands',
    'stock.oemRef': 'OEM Ref',
    'stock.barcode': 'Barcode',
    'stock.name': 'Part Name',
    'stock.brand': 'Brand',
    'stock.category': 'Category',
    'stock.stock': 'Quantity',
    'stock.purchasePrice': 'Purchase Price',
    'stock.retailPrice': 'Retail Price',
    'stock.wholesalePrice': 'Wholesale Price',
    'stock.actions': 'Actions',
    'stock.edit': 'Edit',
    'stock.delete': 'Delete',
    'stock.printBarcode': 'Barcode',
    'stock.publishToMarketplace': 'Publish to Market',
    'stock.publishedBadge': 'On Marketplace',
    'stock.unpublishedBadge': 'Local Stock Only',
    'stock.lowStock': 'Low Stock',
    'stock.outOfStock': 'Out of Stock',
    'stock.shelfLocation': 'Shelf Location',
    'stock.models': 'Compatible Vehicles',
    'stock.referencesCount': 'references',
    'stock.subtitle': 'Full catalog of auto parts, OEM references, barcodes and shelf storage locations',
    'stock.exportCsv': 'Export CSV/Excel',
    'stock.exportCsvTitle': 'Export stock inventory to Excel / CSV compatible spreadsheet',
    'stock.newPartBtn': 'New Auto Part',
    'stock.filterSearchPlaceholder': 'Name, OEM Ref, Barcode...',
    'stock.allCategoriesOption': 'All Categories',
    'stock.allBrandsOption': 'All Brands (Bosch, Valeo...)',
    'stock.allStockLevels': 'All Stock Levels',
    'stock.lowStockOnly': '⚠️ Low / Critical Stock Only',
    'stock.availableOnly': '✅ In Stock Only',
    'stock.thDesignation': 'Designation & OEM Ref',
    'stock.thCategoryBrand': 'Category & Brand',
    'stock.thCompatibility': 'Vehicle Compatibility',
    'stock.thStockShelf': 'Stock & Shelf',
    'stock.thPurchasePrice': 'Purchase Price',
    'stock.thRetailPrice': 'Retail Selling Price',
    'stock.thMarketplace': 'Regional Market',
    'stock.thActions': 'Actions',
    'stock.noPartsFound': 'No auto parts match your search criteria.',
    'stock.unit': 'units',
    'stock.noShelf': 'No shelf',
    'stock.wholesaleShort': 'Wholesale:',
    'stock.syncing': 'Syncing...',
    'stock.published': 'Published',
    'stock.publish': 'Publish',
    'stock.printBarcodeTooltip': 'Print Barcode Label',
    'stock.editTooltip': 'Edit',
    'stock.deleteTooltip': 'Delete',
    'stock.deleteConfirm': 'Are you sure you want to delete',

    // POS & Sales
    'pos.title': 'POS & Cash Register',
    'pos.cart': 'Current Sale Cart',
    'pos.selectCustomer': 'Select Customer',
    'pos.standardCustomer': 'Walk-in Customer (Standard)',
    'pos.subtotal': 'Subtotal',
    'pos.discount': 'Discount',
    'pos.total': 'Total Due',
    'pos.paidAmount': 'Paid Amount',
    'pos.remainingDebt': 'Remaining Debt',
    'pos.paymentCash': 'Cash',
    'pos.paymentCheck': 'Check',
    'pos.paymentCcp': 'CCP Wire',
    'pos.paymentCredit': 'Credit Debt',
    'pos.validateSale': 'Validate & Print Invoice',
    'pos.clearCart': 'Clear Cart',
    'pos.emptyCart': 'Cart is empty, select parts from the list',
    'pos.scanBarcodePlaceholder': 'Scan barcode or search parts here...',
    'pos.barcodeScannerTitle': 'Quick Identification & Barcode Sales',
    'pos.barcodeScannerSub': 'USB Laser Scanner or Camera with automatic addition to cart',
    'pos.walkInCustomer': 'Walk-in Customer (Counter / Cash)',
    'pos.itemsCount': 'items',
    'pos.clearCartBtn': 'Clear',
    'pos.customerLabel': 'Customer',
    'pos.cartEmptyMessage': 'Cart is empty. Click on a part or scan its barcode.',
    'pos.unitPriceShort': 'Unit:',
    'pos.globalDiscount': 'Global Discount',
    'pos.amountGiven': 'Amount Tendered',
    'pos.netToPay': 'NET TO PAY:',
    'pos.dueDebt': 'Remaining Due (Debt/Credit):',
    'pos.changeDue': 'Change Due:',
    'pos.checkoutBtn': 'Validate & Collect Sale',
    'pos.invoiceCreatedSuccess': 'Sale validated successfully!',
    'pos.printPdfBtn': 'Print PDF',
    'pos.searchPlaceholder': 'Part name, OEM Ref, Barcode...',
    'pos.allCategories': 'All categories',
    'pos.allBrands': 'All brands',
    'pos.quickScanCamera': 'Camera Scan',
    'pos.priceRetail': 'Retail',
    'pos.priceWholesale': 'Wholesale',
    'pos.shelf': 'Shelf',

    // Sales History
    'salesHistory.title': 'Sales Invoices History & Delivery Slips',
    'salesHistory.subtitle': 'Review completed sales, export to PDF, settle outstanding credits, and process customer returns',
    'salesHistory.searchPlaceholder': 'Invoice #, Customer Name, Part...',
    'salesHistory.allStatuses': 'All Statuses',
    'salesHistory.paidStatus': '✅ Fully Paid',
    'salesHistory.partialStatus': '⚠️ Partially Paid (Deposit)',
    'salesHistory.creditStatus': '❌ Full Credit Debt',
    'salesHistory.thInvoiceDate': 'Invoice # & Date',
    'salesHistory.thCustomer': 'Customer',
    'salesHistory.thItems': 'Items',
    'salesHistory.thTotal': 'Total Amount',
    'salesHistory.thPaid': 'Paid',
    'salesHistory.thRemaining': 'Remaining (Credit)',
    'salesHistory.thStatus': 'Status',
    'salesHistory.thActions': 'Actions',
    'salesHistory.noSales': 'No sales records found.',
    'salesHistory.settleDebt': 'Settle Credit',
    'salesHistory.processReturn': 'Process Return',
    'salesHistory.printInvoice': 'Print PDF',
    'salesHistory.viewDetails': 'View Details',

    // Common
    'common.save': 'Save',
    'common.cancel': 'Cancel',
    'common.confirm': 'Confirm',
    'common.delete': 'Delete',
    'common.close': 'Close',
    'common.loading': 'Loading...',
    'common.all': 'All',
    'common.yes': 'Yes',
    'common.no': 'No',
    'common.da': 'DZD',
    'common.details': 'Details',
    'common.status': 'Status',
    'common.date': 'Date',
    'common.total': 'Total',
    'common.qty': 'Qty',
    'common.price': 'Price',
    'common.success': 'Success',
    'common.error': 'Error',
  },
};

interface LanguageContextType {
  language: Language;
  setLanguage: (lang: Language) => void;
  t: (key: TranslationKey) => string;
  isRTL: boolean;
}

const LanguageContext = createContext<LanguageContextType>({
  language: 'ar',
  setLanguage: () => {},
  t: (key: TranslationKey) => key,
  isRTL: true,
});

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [language, setLanguageState] = useState<Language>(() => {
    if (typeof window !== 'undefined' && localStorage) {
      const saved = localStorage.getItem('gm_dz_lang') as Language;
      if (saved === 'ar' || saved === 'fr' || saved === 'en') return saved;
    }
    // Default language is Arabic as requested
    return 'ar';
  });

  const setLanguage = (lang: Language) => {
    setLanguageState(lang);
    if (typeof window !== 'undefined' && localStorage) {
      localStorage.setItem('gm_dz_lang', lang);
    }
  };

  const isRTL = language === 'ar';

  useEffect(() => {
    document.documentElement.dir = isRTL ? 'rtl' : 'ltr';
    document.documentElement.lang = language;
    if (isRTL) {
      document.body.classList.add('font-arabic');
      document.documentElement.classList.add('rtl-mode');
    } else {
      document.body.classList.remove('font-arabic');
      document.documentElement.classList.remove('rtl-mode');
    }
  }, [language, isRTL]);

  const t = (key: TranslationKey): string => {
    return translations[language]?.[key] || translations.ar?.[key] || translations.fr[key] || key;
  };

  return (
    <LanguageContext.Provider value={{ language, setLanguage, t, isRTL }}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => useContext(LanguageContext);
