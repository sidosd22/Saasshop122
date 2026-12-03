import React, { useState, useEffect } from 'react';
import { doc, updateDoc } from 'firebase/firestore';
import {
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  sendPasswordResetEmail,
  signOut,
  updateProfile,
  onAuthStateChanged,
} from 'firebase/auth';
import { STORAGE_KEYS, setLocalData } from '../../lib/storage';
import { useLanguage } from '../../context/LanguageContext';
import { formatCurrency, formatRawNumber, formatDA, formatUSDT, formatEUR } from '../../lib/format';
import {
  Shield,
  KeyRound,
  Mail,
  Lock,
  User,
  Phone,
  Building2,
  AlertTriangle,
  CheckCircle2,
  ArrowRight,
  Sparkles,
  LogOut,
  HelpCircle,
  Eye,
  EyeOff,
  Key,
  CreditCard,
  MessageCircle,
  Check,
  Zap,
  Crown,
  Star,
  CheckCircle,
  Globe,
  Coins,
  Copy,
  ShieldCheck,
  DollarSign,
  Upload,
  X,
  FileText,
  Paperclip,
  ShoppingBag,
} from 'lucide-react';
import { auth, db, signUpSaaSStore, fetchUserStoreFromDB, uploadBaridiMobReceipt, SaaSStore, SubscriptionPlan, requestSubscriptionActivationCallable } from '../../lib/firebase';

interface AuthScreenProps {
  onSuccess?: () => void;
  expiredStore?: SaaSStore | null;
  isExpiredMode?: boolean;
  onOpenSuperAdmin?: () => void;
}

const PRICING_PLANS = [
  {
    id: 'Monthly' as SubscriptionPlan,
    name: 'Mensuel Détail',
    durationLabel: '1 Mois',
    totalPrice: 1500,
    monthlyEquiv: 1500,
    badge: null,
    isPopular: false,
    features: [
      '1 500 DA / mois',
      'Caisse POS & Ventes rapides',
      'Stock & Produits illimités',
      'Factures & Devis PDF',
      'Suivi Clients & Fournisseurs',
      'Analyse Intelligente du Stock',
      'Support WhatsApp & Assistance',
    ],
  },
  {
    id: '3 Months' as SubscriptionPlan,
    name: '3 Mois Détail',
    durationLabel: 'Trimestriel',
    totalPrice: 4000,
    monthlyEquiv: 1333,
    badge: 'Économisez 11%',
    isPopular: false,
    features: [
      '~1 333 DA / mois équivalent',
      'Toutes les fonctionnalités incluses',
      'Impression Barcodes / Etiquettes',
      'Gestion Caisse & Dépenses',
      'Analyse & Réassort Auto',
      'Support Prioritaire 7j/7',
    ],
  },
  {
    id: '6 Months' as SubscriptionPlan,
    name: '6 Mois Détail',
    durationLabel: 'Semestriel',
    totalPrice: 7500,
    monthlyEquiv: 1250,
    badge: 'Économisez 17%',
    isPopular: false,
    features: [
      '1 250 DA / mois équivalent',
      'Accès complet sans limites',
      'Sauvegarde Cloud automatique',
      'Multi-utilisateurs & Caisses',
      'Historique & Rapports complets',
      'Support VIP WhatsApp',
    ],
  },
  {
    id: '12 Months' as SubscriptionPlan,
    name: '12 Mois Détail',
    durationLabel: 'Annuel Détail',
    totalPrice: 12000,
    monthlyEquiv: 1000,
    badge: 'Meilleure Offre (-33%)',
    isPopular: true,
    features: [
      '1 000 DA / mois (Meilleur tarif)',
      'Économisez 6 000 DA / an',
      'Accès 1 An complet sans coupure',
      'Toutes les mises à jour incluses',
      'Analyse Intelligente avancée',
      'Assistance Dédiée & Prioritaire',
    ],
  },
  {
    id: 'Importer Monthly' as SubscriptionPlan,
    name: 'Importateurs & Grossistes (1 Mois)',
    durationLabel: '1 Mois Grossiste',
    totalPrice: 12000,
    monthlyEquiv: 12000,
    badge: 'SaaS Grossiste & Bourse',
    isPopular: false,
    features: [
      '12 000 DA / mois',
      'Publication illimitée sur la Bourse Régionale (Aïn M\'lila, El Eulma, etc.)',
      'Gestion Multi-dépôts & Container Achat',
      'Visibilité auprès de +5 000 détaillants',
      'Gestion des tarifs Gros & Réductions volume',
      'Support Dédié Grands Comptes 24/7',
    ],
  },
  {
    id: 'Importer 12 Months' as SubscriptionPlan,
    name: 'Importateurs & Grossistes (12 Mois)',
    durationLabel: '12 Mois Grossiste',
    totalPrice: 144000,
    monthlyEquiv: 12000,
    badge: 'Offre Pro Grossiste An',
    isPopular: true,
    features: [
      '144 000 DA / an (12 000 DA / mois)',
      'Badge Importateur Officiel sur le Marché Régional',
      'Synchronisation Stock Grossiste en temps réel',
      'Accès prioritaire aux demandes d\'approvisionnement',
      'Toutes les options Retail + Wholesaler intégrées',
    ],
  },
];

const RIP_NUMBER = '00799999001434498577';
const USDT_WALLET = 'TJeJ8xQjvAgnoUXgA8rJJJppHKeet71SF7';
const ADMIN_WHATSAPP = '213554225191';
const ADMIN_WHATSAPP_FORMATTED = '+213 554 22 51 91';

export const getPlanPriceDetails = (planId: SubscriptionPlan, method: 'baridimob' | 'stripe' | 'crypto') => {
  if (method === 'stripe') {
    switch (planId) {
      case 'Monthly':
        return { displayPrice: formatRawNumber(10), symbol: '€', monthlySub: formatEUR(10), fullFormatted: formatEUR(10) };
      case '3 Months':
        return { displayPrice: formatRawNumber(25), symbol: '€', monthlySub: `~${formatEUR(8.3)}`, fullFormatted: formatEUR(25) };
      case '6 Months':
        return { displayPrice: formatRawNumber(45), symbol: '€', monthlySub: formatEUR(7.5), fullFormatted: formatEUR(45) };
      case '12 Months':
        return { displayPrice: formatRawNumber(70), symbol: '€', monthlySub: `~${formatEUR(5.8)}`, fullFormatted: formatEUR(70) };
      case 'Importer Monthly':
        return { displayPrice: formatRawNumber(80), symbol: '€', monthlySub: formatEUR(80), fullFormatted: formatEUR(80) };
      case 'Importer 12 Months':
        return { displayPrice: formatRawNumber(800), symbol: '€', monthlySub: `~${formatEUR(66.6)}`, fullFormatted: formatEUR(800) };
      default:
        return { displayPrice: formatRawNumber(70), symbol: '€', monthlySub: `~${formatEUR(5.8)}`, fullFormatted: formatEUR(70) };
    }
  } else if (method === 'crypto') {
    switch (planId) {
      case 'Monthly':
        return { displayPrice: formatRawNumber(12), symbol: 'USDT', monthlySub: formatUSDT(12), fullFormatted: formatUSDT(12) };
      case '3 Months':
        return { displayPrice: formatRawNumber(28), symbol: 'USDT', monthlySub: `~${formatUSDT(9.3)}`, fullFormatted: formatUSDT(28) };
      case '6 Months':
        return { displayPrice: formatRawNumber(50), symbol: 'USDT', monthlySub: `~${formatUSDT(8.3)}`, fullFormatted: formatUSDT(50) };
      case '12 Months':
        return { displayPrice: formatRawNumber(75), symbol: 'USDT', monthlySub: `~${formatUSDT(6.25)}`, fullFormatted: formatUSDT(75) };
      case 'Importer Monthly':
        return { displayPrice: formatRawNumber(90), symbol: 'USDT', monthlySub: formatUSDT(90), fullFormatted: formatUSDT(90) };
      case 'Importer 12 Months':
        return { displayPrice: formatRawNumber(900), symbol: 'USDT', monthlySub: formatUSDT(75), fullFormatted: formatUSDT(900) };
      default:
        return { displayPrice: formatRawNumber(75), symbol: 'USDT', monthlySub: `~${formatUSDT(6.25)}`, fullFormatted: formatUSDT(75) };
    }
  } else {
    // BaridiMob (DA)
    switch (planId) {
      case 'Monthly':
        return { displayPrice: formatRawNumber(1500), symbol: 'DA', monthlySub: formatDA(1500), fullFormatted: formatDA(1500) };
      case '3 Months':
        return { displayPrice: formatRawNumber(4000), symbol: 'DA', monthlySub: `~${formatDA(1333)}`, fullFormatted: formatDA(4000) };
      case '6 Months':
        return { displayPrice: formatRawNumber(7500), symbol: 'DA', monthlySub: formatDA(1250), fullFormatted: formatDA(7500) };
      case '12 Months':
        return { displayPrice: formatRawNumber(12000), symbol: 'DA', monthlySub: formatDA(1000), fullFormatted: formatDA(12000) };
      case 'Importer Monthly':
        return { displayPrice: formatRawNumber(12000), symbol: 'DA', monthlySub: formatDA(12000), fullFormatted: formatDA(12000) };
      case 'Importer 12 Months':
        return { displayPrice: formatRawNumber(144000), symbol: 'DA', monthlySub: formatDA(12000), fullFormatted: formatDA(144000) };
      default:
        return { displayPrice: formatRawNumber(12000), symbol: 'DA', monthlySub: formatDA(1000), fullFormatted: formatDA(12000) };
    }
  }
};

export interface LocalizedPlanItem {
  id: SubscriptionPlan;
  name: string;
  durationLabel: string;
  badge: string | null;
  isPopular: boolean;
  features: string[];
}

export const getLocalizedPlan = (
  planId: SubscriptionPlan,
  lang: 'ar' | 'fr' | 'en',
  paymentMethod: 'baridimob' | 'stripe' | 'crypto'
): LocalizedPlanItem => {
  const priceInfo = getPlanPriceDetails(planId, paymentMethod);

  if (lang === 'ar') {
    switch (planId) {
      case 'Monthly':
        return {
          id: 'Monthly',
          name: 'شهري (تجزئة)',
          durationLabel: '1 شهر',
          badge: null,
          isPopular: false,
          features: [
            `${priceInfo.monthlySub} / شهرياً`,
            'نقطة البيع POS والمبيعات السريعة',
            'مخزون ومنتجات غير محدودة',
            'فواتير وعروض أسعار PDF',
            'متابعة الزبائن والموردين والديون',
            'تحليل المخزون الذكي والتنبيهات',
            'دعم فني ومساعدة عبر واتساب',
          ],
        };
      case '3 Months':
        return {
          id: '3 Months',
          name: 'فصلي (3 أشهر)',
          durationLabel: 'فصلي (3 أشهر)',
          badge: 'وفر 11%',
          isPopular: false,
          features: [
            `~${priceInfo.monthlySub} / شهرياً معادل`,
            'جميع ميزات النظام مشمولة',
            'طباعة الباركود والملصقات',
            'إدارة الصندوق والمصاريف',
            'التحليل والتزويد التلقائي',
            'دعم فني ذو أولوية 7/7',
          ],
        };
      case '6 Months':
        return {
          id: '6 Months',
          name: 'سداسي (6 أشهر)',
          durationLabel: 'سداسي (6 أشهر)',
          badge: 'وفر 17%',
          isPopular: false,
          features: [
            `${priceInfo.monthlySub} / شهرياً معادل`,
            'وصول كامل بدون قيود',
            'نسخ احتياطي سحابي تلقائي',
            'متعدد المستخدمين ونقاط البيع',
            'سجل وتقارير مفصلة',
            'دعم VIP مخصص عبر واتساب',
          ],
        };
      case '12 Months':
        const saveAnnualAr =
          paymentMethod === 'stripe'
            ? 'وفر 60 € / سنوياً'
            : paymentMethod === 'crypto'
            ? 'وفر 67 USDT / سنوياً'
            : 'وفر 6 000 دج / سنوياً';
        return {
          id: '12 Months',
          name: 'سنوي (تجزئة)',
          durationLabel: 'سنوي (تجزئة)',
          badge: 'أفضل عرض (خصم 33%)',
          isPopular: true,
          features: [
            `${priceInfo.monthlySub} / شهرياً (أفضل سعر)`,
            saveAnnualAr,
            'وصول سنوي كامل بدون انقطاع',
            'جميع التحديثات مجاناً وبشكل دائم',
            'تحليلات ذكية متقدمة للمبيعات',
            'مساعدة مخصصة وفورية',
          ],
        };
      case 'Importer Monthly':
        return {
          id: 'Importer Monthly',
          name: 'شهر واحد (جملة)',
          durationLabel: 'شهر واحد (جملة)',
          badge: 'نظام الجملة والبورصة',
          isPopular: false,
          features: [
            `${priceInfo.monthlySub} / شهرياً`,
            'نشر غير محدود في البورصة الإقليمية (عين مليلة، العلمة...)',
            'إدارة المستودعات المتعددة وحاويات الشراء',
            'ظهور أمام أكثر من 5,000 تاجر تجزئة',
            'إدارة أسعار الجملة وخصومات الكميات',
            'دعم مخصص لكبار العملاء 24/7',
          ],
        };
      case 'Importer 12 Months':
        return {
          id: 'Importer 12 Months',
          name: 'عرض احترافي للجملة (سنوي)',
          durationLabel: '12 شهر (جملة)',
          badge: 'عرض احترافي للجملة (سنوي)',
          isPopular: true,
          features: [
            `${priceInfo.fullFormatted} / سنوياً (${priceInfo.monthlySub} / شهر)`,
            'شارة مستورد رسمي في السوق الإقليمي',
            'مزامنة مخزون الجملة لحظياً',
            'أولوية في طلبات التوريد والشراء',
            'جميع خيارات التجزئة والجملة مدمجة',
          ],
        };
      default:
        return {
          id: planId,
          name: 'خطة الاشتراك',
          durationLabel: 'اشتراك',
          badge: null,
          isPopular: false,
          features: ['جميع ميزات النظام مشمولة'],
        };
    }
  }

  if (lang === 'en') {
    switch (planId) {
      case 'Monthly':
        return {
          id: 'Monthly',
          name: 'Monthly Retail',
          durationLabel: '1 Month',
          badge: null,
          isPopular: false,
          features: [
            `${priceInfo.monthlySub} / month`,
            'POS Register & Fast Checkout',
            'Unlimited Stock & Products',
            'PDF Invoices & Quotations',
            'Customer & Supplier Tracking',
            'Smart Inventory Analysis',
            'WhatsApp Support & Assistance',
          ],
        };
      case '3 Months':
        return {
          id: '3 Months',
          name: 'Quarterly (3 Months)',
          durationLabel: 'Quarterly',
          badge: 'Save 11%',
          isPopular: false,
          features: [
            `~${priceInfo.monthlySub} / month equivalent`,
            'All Core Features Included',
            'Barcode & Label Printing',
            'Cash Register & Expense Tracking',
            'Auto Restock & Analysis',
            'Priority Support 7/7',
          ],
        };
      case '6 Months':
        return {
          id: '6 Months',
          name: 'Semi-Annual (6 Months)',
          durationLabel: 'Semi-Annual',
          badge: 'Save 17%',
          isPopular: false,
          features: [
            `${priceInfo.monthlySub} / month equivalent`,
            'Full Unrestricted Access',
            'Automatic Cloud Backup',
            'Multi-User & Multi-Cashier',
            'Detailed History & Reports',
            'VIP WhatsApp Support',
          ],
        };
      case '12 Months':
        const saveAnnualEn =
          paymentMethod === 'stripe'
            ? 'Save 60 € / year'
            : paymentMethod === 'crypto'
            ? 'Save 67 USDT / year'
            : 'Save 6,000 DA / year';
        return {
          id: '12 Months',
          name: 'Annual Retail',
          durationLabel: 'Annual Retail',
          badge: 'Best Value (-33%)',
          isPopular: true,
          features: [
            `${priceInfo.monthlySub} / month (Best rate)`,
            saveAnnualEn,
            '1 Full Year Uninterrupted Access',
            'All Updates Included',
            'Advanced Smart Analytics',
            'Dedicated Priority Support',
          ],
        };
      case 'Importer Monthly':
        return {
          id: 'Importer Monthly',
          name: '1 Month Wholesaler',
          durationLabel: '1 Month Wholesaler',
          badge: 'Wholesaler SaaS & Bourse',
          isPopular: false,
          features: [
            `${priceInfo.monthlySub} / month`,
            'Unlimited Posting on Regional Bourse (Ain M\'lila, El Eulma, etc.)',
            'Multi-Warehouse & Import Container Management',
            'Visibility to 5,000+ Retailers',
            'Wholesale Pricing & Volume Discounts',
            'Dedicated Key Account Support 24/7',
          ],
        };
      case 'Importer 12 Months':
        return {
          id: 'Importer 12 Months',
          name: 'Importers & Wholesalers (12 Months)',
          durationLabel: '12 Months Wholesaler',
          badge: 'Wholesaler Annual Pro',
          isPopular: true,
          features: [
            `${priceInfo.fullFormatted} / year (${priceInfo.monthlySub} / month)`,
            'Official Importer Badge on Regional Market',
            'Real-Time Wholesale Stock Sync',
            'Priority Access to Sourcing Requests',
            'All Retail + Wholesaler Features Integrated',
          ],
        };
      default:
        return {
          id: planId,
          name: 'Subscription Plan',
          durationLabel: 'Subscription',
          badge: null,
          isPopular: false,
          features: ['All system features available'],
        };
    }
  }

  // French (default)
  switch (planId) {
    case 'Monthly':
      return {
        id: 'Monthly',
        name: 'Mensuel Détail',
        durationLabel: '1 Mois',
        badge: null,
        isPopular: false,
        features: [
          `${priceInfo.monthlySub} / mois`,
          'Caisse POS & Ventes rapides',
          'Stock & Produits illimités',
          'Factures & Devis PDF',
          'Suivi Clients & Fournisseurs',
          'Analyse Intelligente du Stock',
          'Support WhatsApp & Assistance',
        ],
      };
    case '3 Months':
      return {
        id: '3 Months',
        name: '3 Mois Détail',
        durationLabel: 'Trimestriel',
        badge: 'Économisez 11%',
        isPopular: false,
        features: [
          `~${priceInfo.monthlySub} / mois équivalent`,
          'Toutes les fonctionnalités incluses',
          'Impression Barcodes / Etiquettes',
          'Gestion Caisse & Dépenses',
          'Analyse & Réassort Auto',
          'Support Prioritaire 7j/7',
        ],
      };
    case '6 Months':
      return {
        id: '6 Months',
        name: '6 Mois Détail',
        durationLabel: 'Semestriel',
        badge: 'Économisez 17%',
        isPopular: false,
        features: [
          `${priceInfo.monthlySub} / mois équivalent`,
          'Accès complet sans limites',
          'Sauvegarde Cloud automatique',
          'Multi-utilisateurs & Caisses',
          'Historique & Rapports complets',
          'Support VIP WhatsApp',
        ],
      };
    case '12 Months':
      const saveAnnualFr =
        paymentMethod === 'stripe'
          ? 'Économisez 60 € / an'
          : paymentMethod === 'crypto'
          ? 'Économisez 67 USDT / an'
          : 'Économisez 6 000 DA / an';
      return {
        id: '12 Months',
        name: '12 Mois Détail',
        durationLabel: 'Annuel Détail',
        badge: 'Meilleure Offre (-33%)',
        isPopular: true,
        features: [
          `${priceInfo.monthlySub} / mois (Meilleur tarif)`,
          saveAnnualFr,
          'Accès 1 An complet sans coupure',
          'Toutes les mises à jour incluses',
          'Analyse Intelligente avancée',
          'Assistance Dédiée & Prioritaire',
        ],
      };
    case 'Importer Monthly':
      return {
        id: 'Importer Monthly',
        name: 'Importateurs & Grossistes (1 Mois)',
        durationLabel: '1 Mois Grossiste',
        badge: 'SaaS Grossiste & Bourse',
        isPopular: false,
        features: [
          `${priceInfo.monthlySub} / mois`,
          'Publication illimitée sur la Bourse Régionale (Aïn M\'lila, El Eulma, etc.)',
          'Gestion Multi-dépôts & Container Achat',
          'Visibilité auprès de +5 000 détaillants',
          'Gestion des tarifs Gros & Réductions volume',
          'Support Dédié Grands Comptes 24/7',
        ],
      };
    case 'Importer 12 Months':
      return {
        id: 'Importer 12 Months',
        name: 'Importateurs & Grossistes (12 Mois)',
        durationLabel: '12 Mois Grossiste',
        badge: 'Offre Pro Grossiste An',
        isPopular: true,
        features: [
          `${priceInfo.fullFormatted} / an (${priceInfo.monthlySub} / mois)`,
          'Badge Importateur Officiel sur le Marché Régional',
          'Synchronisation Stock Grossiste en temps réel',
          'Accès prioritaire aux demandes d\'approvisionnement',
          'Toutes les options Retail + Wholesaler intégrées',
        ],
      };
    default:
      return {
        id: planId,
        name: 'Formule Abonnement',
        durationLabel: 'Abonnement',
        badge: null,
        isPopular: false,
        features: ['Toutes les fonctionnalités incluses'],
      };
  }
};

export const AuthScreen: React.FC<AuthScreenProps> = ({
  onSuccess,
  expiredStore,
  isExpiredMode = false,
  onOpenSuperAdmin,
}) => {
  const { language, setLanguage, t } = useLanguage();
  const [mode, setMode] = useState<'login' | 'register' | 'forgot' | 'expired'>(
    isExpiredMode ? 'expired' : 'login'
  );

  // Form fields
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [companyName, setCompanyName] = useState('');
  const [ownerName, setOwnerName] = useState('');
  const [phone, setPhone] = useState('');
  const [selectedPlan, setSelectedPlan] = useState<SubscriptionPlan>('12 Months');
  const [copiedRip, setCopiedRip] = useState(false);
  const [copiedUsdt, setCopiedUsdt] = useState(false);
  const [paymentMethod, setPaymentMethod] = useState<'baridimob' | 'stripe' | 'crypto'>('baridimob');
  const [receiptFile, setReceiptFile] = useState<File | null>(null);
  const [receiptPreview, setReceiptPreview] = useState<string | null>(null);

  const localizedPlans = PRICING_PLANS.map((p) => getLocalizedPlan(p.id, language, paymentMethod));
  const activePlan = getLocalizedPlan(selectedPlan, language, paymentMethod);

  // Feedback states
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Listen to Firebase auth state for instant auto-redirect if already logged in
  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, (user) => {
      if (user) {
        console.log('[AuthScreen] Active Firebase Auth session detected:', user.email);
        const userObj = {
          id: user.uid,
          name: user.displayName || user.email?.split('@')[0] || 'Gérant Principal',
          email: user.email || '',
          role: 'admin',
        };
        localStorage.setItem('autoparts_dz_current_user', JSON.stringify(userObj));
        localStorage.setItem('gm_dz_current_user', JSON.stringify(userObj));
        setLocalData(STORAGE_KEYS.CURRENT_USER, userObj);
        onSuccess?.();
      }
    });
    return () => unsubscribe();
  }, [onSuccess]);

  const clearMessages = () => {
    setError(null);
    setSuccessMsg(null);
  };

  const handleBuyerAccess = () => {
    const buyerUserObj = {
      id: 'guest-buyer-uid',
      name: 'Acheteur Client (Gratuit)',
      email: 'acheteur@garagemanager.dz',
      role: 'acheteur' as const,
      isBuyerGuest: true,
    };
    try {
      localStorage.setItem('autoparts_dz_current_user', JSON.stringify(buyerUserObj));
      localStorage.setItem('gm_dz_current_user', JSON.stringify(buyerUserObj));
    } catch (e) {
      // ignore
    }
    setLocalData(STORAGE_KEYS.CURRENT_USER, buyerUserObj);
    setSuccessMsg('Accès Acheteur Final activé ! Redirection...');
    if (onSuccess) onSuccess();
  };

  const handleManagerDemoAccess = () => {
    const demoManagerObj = {
      id: 'demo-manager-uid',
      name: 'Gérant Magasin (Démo DZ)',
      email: 'demo@garagemanager.dz',
      role: 'admin' as const,
    };
    try {
      localStorage.setItem('autoparts_dz_current_user', JSON.stringify(demoManagerObj));
      localStorage.setItem('gm_dz_current_user', JSON.stringify(demoManagerObj));
      localStorage.setItem('gm_dz_view_mode', 'app');
    } catch (e) {
      // ignore
    }
    setLocalData(STORAGE_KEYS.CURRENT_USER, demoManagerObj);
    setSuccessMsg(language === 'ar' ? 'تم تفعيل الوضع التجريبي كمدير للمحل بنجاح! جاري الدخول...' : 'Accès Démo Gérant activé ! Redirection...');
    if (onSuccess) onSuccess();
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMessages();
    if (!email || !password) {
      setError('Veuillez remplir votre email et mot de passe.');
      return;
    }
    setLoading(true);
    try {
      try {
        localStorage.removeItem('autoparts_dz_current_user');
        localStorage.removeItem('gm_dz_current_user');
      } catch (e) {
        // ignore
      }

      const cleanEmail = email.trim().toLowerCase();

      console.log('[Firebase Auth Login] Attempting signInWithEmailAndPassword...', { email: cleanEmail });
      const cred = await signInWithEmailAndPassword(auth, cleanEmail, password);
      console.log('[Firebase Auth Login] signInWithEmailAndPassword SUCCESS:', cred.user.uid);

      // Récupération de la configuration depuis Firestore (Unique Source of Truth)
      const store = await fetchUserStoreFromDB(cleanEmail, cred.user.uid);

      let userRole = cleanEmail === 'superadmin@garagemanager.dz' ? 'super_admin' : 'vendeur';
      let storeName = cred.user.displayName || 'Gérant';

      if (store) {
        userRole = store.role || (cleanEmail === 'superadmin@garagemanager.dz' ? 'super_admin' : 'admin');
        storeName = store.ownerName || store.companyName || store.storeName || storeName;
      } else if (cleanEmail === 'superadmin@garagemanager.dz') {
        userRole = 'super_admin';
      }

      const loggedInUserObj = {
        id: cred.user.uid,
        name: storeName,
        email: cred.user.email || cleanEmail,
        role: userRole,
      };

      localStorage.setItem('autoparts_dz_current_user', JSON.stringify(loggedInUserObj));
      localStorage.setItem('gm_dz_current_user', JSON.stringify(loggedInUserObj));
      setLocalData(STORAGE_KEYS.CURRENT_USER, loggedInUserObj);

      setSuccessMsg('Connexion réussie ! Redirection...');

      if (userRole === 'super_admin' || cleanEmail === 'superadmin@garagemanager.dz') {
        onOpenSuperAdmin?.();
      } else {
        onSuccess?.();
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      if (msg.includes('auth/user-not-found') || msg.includes('auth/invalid-credential') || msg.includes('auth/wrong-password')) {
        setError('Email ou mot de passe incorrect.');
      } else if (msg.includes('auth/invalid-email')) {
        setError('Adresse email invalide.');
      } else {
        setError('Erreur de connexion : ' + msg);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleForgot = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMessages();
    if (!email) {
      setError('Veuillez saisir votre adresse email.');
      return;
    }
    setLoading(true);
    try {
      await sendPasswordResetEmail(auth, email.trim());
      setSuccessMsg('Un email de réinitialisation a été envoyé à ' + email);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError('Erreur lors de l\'envoi de l\'email : ' + msg);
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (setError) setError('');
    if (setSuccessMsg) setSuccessMsg('');
    
    if (!email || !password || !companyName || !ownerName || !phone) {
      setError('Veuillez remplir tous les champs requis pour la boutique.');
      return;
    }

    if (password.length < 6) {
      setError('Le mot de passe doit contenir au moins 6 caractères.');
      return;
    }

    setLoading(true);
    try {
      // 1. حساب آمن وتشفير تلقائي مدمج في حسابات جوجل Firebase Auth
      const credential = await createUserWithEmailAndPassword(auth, email.trim(), password);
      const uid = credential.user.uid;

      try {
        await updateProfile(credential.user, { displayName: ownerName });
      } catch (err) {
        console.warn('Update profile fallback:', err);
      }

      // 2. إنشاء المتجر في قاعدة البيانات بدون حقل كلمة المرور الضعيف
      const finalPlan = selectedPlan && selectedPlan !== 'Demo' ? selectedPlan : 'Standard';
      await signUpSaaSStore({
        email: email.trim(),
        storeName: companyName,
        companyName,
        ownerName,
        phone,
        plan: finalPlan,
        ownerId: uid,
        paymentMethod: 'trial',
        paymentStatus: 'active',
      });

      if (setSuccessMsg) setSuccessMsg("Boutique créée avec succès ! جاري التوجيه...");
      setTimeout(() => {
        window.location.reload();
      }, 500);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      if (setError) setError('Erreur d\'inscription: ' + msg);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await signOut(auth);
    } catch (err) {
      console.error('Logout error', err);
    }
    localStorage.removeItem('autoparts_dz_current_user');
    localStorage.removeItem('gm_dz_current_user');
    window.location.reload();
  };

  const handleCopyText = (text: string, type: 'rip' | 'usdt') => {
    navigator.clipboard.writeText(text);
    if (type === 'rip') {
      setCopiedRip(true);
      setTimeout(() => setCopiedRip(false), 2000);
    } else {
      setCopiedUsdt(true);
      setTimeout(() => setCopiedUsdt(false), 2000);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setReceiptFile(file);
      if (file.type.startsWith('image/')) {
        const reader = new FileReader();
        reader.onloadend = () => {
          setReceiptPreview(reader.result as string);
        };
        reader.readAsDataURL(file);
      } else {
        setReceiptPreview(null);
      }
    }
  };

  const handleRemoveFile = () => {
    setReceiptFile(null);
    setReceiptPreview(null);
  };

  const handleWhatsAppActivation = async () => {
    clearMessages();
    const storeNameVal = companyName || expiredStore?.storeName || 'Mon Magasin';
    const ownerNameVal = ownerName || expiredStore?.ownerName || email;
    const priceObj = getPlanPriceDetails(selectedPlan, paymentMethod);

    if (paymentMethod !== 'stripe' && !receiptFile) {
      setError('Veuillez téléverser la capture de votre reçu (BaridiMob / USDT) pour validation.');
      return;
    }

    setLoading(true);
    let receiptUrl = '';
    try {
      if (receiptFile) {
        receiptUrl = await uploadBaridiMobReceipt(receiptFile, storeNameVal || email);
      }

      const targetStoreId = expiredStore?.id || auth.currentUser?.uid;
      if (targetStoreId) {
        await requestSubscriptionActivationCallable({
          storeId: targetStoreId,
          plan: selectedPlan,
          paymentMethod: paymentMethod,
          receiptUrl: receiptUrl,
          phone: phone || expiredStore?.phone || '',
        }).catch(async () => {
          // Fallback if needed
          const storeRef = doc(db, 'stores', targetStoreId);
          await updateDoc(storeRef, {
            paymentStatus: 'pending_verification',
            paymentReceiptUrl: receiptUrl,
            paymentMethod: paymentMethod,
            requestedPlan: selectedPlan
          });
        });
      }

      let text = `*DEMANDE D'ACTIVATION SaaS GARAGE MANAGER DZ*\n\n`;
      text += `🏬 *Boutique :* ${storeNameVal}\n`;
      text += `👤 *Propriétaire :* ${ownerNameVal}\n`;
      if (email || expiredStore?.email) text += `📧 *Email :* ${email || expiredStore?.email}\n`;
      text += `💳 *Forfait Choisi :* ${selectedPlan}\n`;
      text += `💰 *Montant :* ${priceObj.fullFormatted}\n`;
      text += `💳 *Mode de Paiement :* ${paymentMethod.toUpperCase()}\n`;
      if (receiptUrl) text += `📄 *Lien du reçu :* ${receiptUrl}\n`;

      const waUrl = `https://wa.me/${ADMIN_WHATSAPP}?text=${encodeURIComponent(text)}`;
      window.open(waUrl, '_blank');

      setSuccessMsg("Reçu enregistré ! Demande en cours de vérification par l'administrateur.");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError("Erreur lors de l'envoi : " + msg);
    } finally {
      setLoading(false);
    }
  };

  const renderCurrencyAndPaymentSection = () => {
    const priceObj = getPlanPriceDetails(selectedPlan, paymentMethod);
    return (
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-5">
        {/* Currency Switcher */}
        <div>
          <label className="block text-xs font-black text-cyan-300 uppercase tracking-wider mb-2.5 text-center sm:text-left">
            {t('auth.chooseCurrency')}
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <button
              type="button"
              onClick={() => { setPaymentMethod('baridimob'); clearMessages(); }}
              className={`py-3 px-4 rounded-xl border text-xs font-bold flex items-center justify-center gap-2 transition-all cursor-pointer ${
                paymentMethod === 'baridimob'
                  ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white border-cyan-400 shadow-lg shadow-cyan-500/20'
                  : 'bg-slate-950 text-slate-400 border-slate-800 hover:border-slate-700 hover:text-white'
              }`}
            >
              <Coins className="w-4 h-4 text-cyan-400" />
              <span>🇩🇿 DA (Dinar Algérien)</span>
            </button>

            <button
              type="button"
              onClick={() => { setPaymentMethod('crypto'); clearMessages(); }}
              className={`py-3 px-4 rounded-xl border text-xs font-bold flex items-center justify-center gap-2 transition-all cursor-pointer ${
                paymentMethod === 'crypto'
                  ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white border-cyan-400 shadow-lg shadow-cyan-500/20'
                  : 'bg-slate-950 text-slate-400 border-slate-800 hover:border-slate-700 hover:text-white'
              }`}
            >
              <Globe className="w-4 h-4 text-cyan-400" />
              <span>🪙 USDT (Crypto TRC20)</span>
            </button>

            <button
              type="button"
              onClick={() => { setPaymentMethod('stripe'); clearMessages(); }}
              className={`py-3 px-4 rounded-xl border text-xs font-bold flex items-center justify-center gap-2 transition-all cursor-pointer ${
                paymentMethod === 'stripe'
                  ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white border-cyan-400 shadow-lg shadow-cyan-500/20'
                  : 'bg-slate-950 text-slate-400 border-slate-800 hover:border-slate-700 hover:text-white'
              }`}
            >
              <CreditCard className="w-4 h-4 text-cyan-400" />
              <span>🇪🇺 EUR (Wise / Carte)</span>
            </button>
          </div>
        </div>

        {/* Payment Details Box */}
        <div className="bg-slate-950 border border-slate-800 rounded-xl p-4 space-y-4">
          {/* DA Payment Info */}
          {paymentMethod === 'baridimob' && (
            <div className="space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 bg-slate-900 p-3.5 rounded-xl border border-slate-800">
                <div>
                  <span className="text-[11px] font-semibold text-slate-400 block">
                    {t('auth.ripLabel')}
                  </span>
                  <span className="text-sm sm:text-base font-mono font-black text-cyan-300 tracking-wider">
                    {RIP_NUMBER}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => handleCopyText(RIP_NUMBER, 'rip')}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-cyan-400 hover:text-cyan-300 rounded-lg text-xs font-bold flex items-center justify-center gap-1.5 transition-all self-start sm:self-auto cursor-pointer border border-slate-700"
                >
                  <Copy className="w-3.5 h-3.5" />
                  <span>{copiedRip ? t('auth.copiedRipBtn') : t('auth.copyRipBtn')}</span>
                </button>
              </div>

              {/* Receipt Upload Input */}
              <div className="space-y-1.5">
                <label className="block text-xs font-bold text-slate-300">
                  {t('auth.uploadReceipt')}
                </label>
                {!receiptFile ? (
                  <label className="flex flex-col items-center justify-center w-full h-24 border-2 border-dashed border-slate-700 hover:border-cyan-500 rounded-xl cursor-pointer bg-slate-900/60 hover:bg-slate-900 transition-all p-3 text-center">
                    <Upload className="w-6 h-6 text-cyan-400 mb-1" />
                    <span className="text-xs text-slate-300 font-bold">
                      {t('auth.uploadReceiptHint')}
                    </span>
                    <span className="text-[10px] text-slate-500 mt-0.5">
                      {t('auth.maxSize10MB')}
                    </span>
                    <input
                      type="file"
                      accept="image/*,.pdf"
                      onChange={handleFileChange}
                      className="hidden"
                    />
                  </label>
                ) : (
                  <div className="flex items-center justify-between p-3 bg-slate-900 border border-slate-700 rounded-xl">
                    <div className="flex items-center gap-3">
                      {receiptPreview ? (
                        <img
                          src={receiptPreview}
                          alt="Reçu"
                          className="w-12 h-12 object-cover rounded-lg border border-slate-700"
                        />
                      ) : (
                        <div className="w-10 h-10 bg-slate-800 rounded-lg flex items-center justify-center text-cyan-400">
                          <FileText className="w-5 h-5" />
                        </div>
                      )}
                      <div className="text-xs">
                        <p className="font-bold text-white truncate max-w-[180px]">
                          {receiptFile.name}
                        </p>
                        <p className="text-[10px] text-slate-400">
                          {(receiptFile.size / 1024).toFixed(1)} Ko &bull; {t('auth.readyToSend')}
                        </p>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={handleRemoveFile}
                      className="p-1.5 bg-slate-800 hover:bg-red-500/20 text-slate-400 hover:text-red-400 rounded-lg transition-colors cursor-pointer"
                      title="Supprimer"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                )}
              </div>

              {/* Action Button */}
              <button
                type="button"
                disabled={loading}
                onClick={handleWhatsAppActivation}
                className="w-full py-3.5 px-4 bg-emerald-600 hover:bg-emerald-500 text-white font-black rounded-xl shadow-lg shadow-emerald-600/20 flex items-center justify-center gap-2 transition-all cursor-pointer text-sm"
              >
                <MessageCircle className="w-5 h-5" />
                <span>
                  {t('auth.validatePlanWhatsapp')} (<span dir="ltr" className="inline-block font-mono font-black">{priceObj.fullFormatted}</span>)
                </span>
              </button>
            </div>
          )}

          {/* USDT Payment Info */}
          {paymentMethod === 'crypto' && (
            <div className="space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 bg-slate-900 p-3.5 rounded-xl border border-slate-800">
                <div className="overflow-hidden">
                  <span className="text-[11px] font-semibold text-slate-400 block">
                    {t('auth.usdtWalletLabel')}
                  </span>
                  <span dir="ltr" className="text-xs sm:text-sm font-mono font-black text-cyan-300 tracking-wide block truncate">
                    {USDT_WALLET}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => handleCopyText(USDT_WALLET, 'usdt')}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-cyan-400 hover:text-cyan-300 rounded-lg text-xs font-bold flex items-center justify-center gap-1.5 transition-all self-start sm:self-auto cursor-pointer border border-slate-700 shrink-0"
                >
                  <Copy className="w-3.5 h-3.5" />
                  <span>{copiedUsdt ? t('auth.copiedWallet') : t('auth.copyWallet')}</span>
                </button>
              </div>

              {/* Receipt Upload Input */}
              <div className="space-y-1.5">
                <label className="block text-xs font-bold text-slate-300">
                  {t('auth.uploadUsdtProof')}
                </label>
                {!receiptFile ? (
                  <label className="flex flex-col items-center justify-center w-full h-24 border-2 border-dashed border-slate-700 hover:border-cyan-500 rounded-xl cursor-pointer bg-slate-900/60 hover:bg-slate-900 transition-all p-3 text-center">
                    <Upload className="w-6 h-6 text-cyan-400 mb-1" />
                    <span className="text-xs text-slate-300 font-bold">
                      {t('auth.uploadUsdtProofHint')}
                    </span>
                    <input
                      type="file"
                      accept="image/*,.pdf"
                      onChange={handleFileChange}
                      className="hidden"
                    />
                  </label>
                ) : (
                  <div className="flex items-center justify-between p-3 bg-slate-900 border border-slate-700 rounded-xl">
                    <div className="flex items-center gap-3">
                      {receiptPreview ? (
                        <img
                          src={receiptPreview}
                          alt="Transaction USDT"
                          className="w-12 h-12 object-cover rounded-lg border border-slate-700"
                        />
                      ) : (
                        <div className="w-10 h-10 bg-slate-800 rounded-lg flex items-center justify-center text-cyan-400">
                          <FileText className="w-5 h-5" />
                        </div>
                      )}
                      <div className="text-xs">
                        <p className="font-bold text-white truncate max-w-[180px]">
                          {receiptFile.name}
                        </p>
                        <p className="text-[10px] text-slate-400">
                          {(receiptFile.size / 1024).toFixed(1)} Ko &bull; {t('auth.readyToSend')}
                        </p>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={handleRemoveFile}
                      className="p-1.5 bg-slate-800 hover:bg-red-500/20 text-slate-400 hover:text-red-400 rounded-lg transition-colors cursor-pointer"
                      title="Supprimer"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                )}
              </div>

              {/* Action Button */}
              <button
                type="button"
                disabled={loading}
                onClick={handleWhatsAppActivation}
                className="w-full py-3.5 px-4 bg-emerald-600 hover:bg-emerald-500 text-white font-black rounded-xl shadow-lg shadow-emerald-600/20 flex items-center justify-center gap-2 transition-all cursor-pointer text-sm"
              >
                <MessageCircle className="w-5 h-5" />
                <span>
                  {t('auth.validatePlanWhatsapp')} USDT (<span dir="ltr" className="inline-block font-mono font-black">{priceObj.fullFormatted}</span>)
                </span>
              </button>
            </div>
          )}

          {/* EUR Payment Info */}
          {paymentMethod === 'stripe' && (
            <div className="space-y-3 text-center p-2">
              <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2">
                <span className="px-3 py-1 bg-cyan-500/10 text-cyan-300 text-xs font-bold rounded-full border border-cyan-500/20 inline-block">
                  {t('auth.euroPayment')}
                </span>
                <p className="text-xs text-slate-300 leading-relaxed">
                  {t('auth.euroPaymentDesc')} (<strong className="text-cyan-300">{activePlan.name} - <span dir="ltr" className="inline-block font-mono">{priceObj.fullFormatted}</span></strong>)
                </p>
              </div>

              <button
                type="button"
                onClick={handleWhatsAppActivation}
                className="w-full py-4 px-4 bg-emerald-600 hover:bg-emerald-500 text-white font-extrabold rounded-xl shadow-lg shadow-emerald-600/25 flex items-center justify-center gap-2 transition-all cursor-pointer text-sm sm:text-base"
              >
                <MessageCircle className="w-5 h-5" />
                <span>
                  {t('auth.subscribeWhatsapp')} (Euro - <span dir="ltr" className="inline-block font-mono font-black">{priceObj.fullFormatted}</span>)
                </span>
              </button>
            </div>
          )}
        </div>
      </div>
    );
  };

  // EXPIRED SUBSCRIPTION VIEW
  if (mode === 'expired' || isExpiredMode) {
    return (
      <div className="min-h-screen bg-slate-950 text-white flex flex-col items-center justify-center p-4 py-10">
        <div className="max-w-4xl w-full bg-slate-900 border border-red-500/40 rounded-3xl shadow-2xl overflow-hidden animate-fade-in space-y-6 p-6 sm:p-8">
          <div className="text-center space-y-3">
            <div className="w-16 h-16 bg-red-500/10 border border-red-500/30 rounded-2xl flex items-center justify-center mx-auto text-red-400 shadow-lg">
              <AlertTriangle className="w-8 h-8 animate-bounce" />
            </div>

            <div className="space-y-1">
              <span className="px-3.5 py-1 bg-red-500/20 text-red-300 text-xs font-bold uppercase tracking-wider rounded-full border border-red-500/30">
                {t('auth.expiredTitle')}
              </span>
              <h1 className="text-2xl font-black text-white">
                {t('auth.expiredTitle')} • Garage Manager DZ
              </h1>
              <p className="text-slate-300 text-xs sm:text-sm max-w-lg mx-auto">
                {t('auth.expiredSubtitle')}
              </p>
            </div>

            {expiredStore && (
              <div className="bg-slate-950/80 rounded-2xl p-3.5 border border-slate-800 text-left max-w-md mx-auto grid grid-cols-3 gap-2 text-xs">
                <div>
                  <span className="text-slate-500 block text-[10px]">{t('auth.storeLabel')}</span>
                  <span className="font-bold text-white truncate block">{expiredStore.storeName}</span>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px]">{t('auth.managerLabel')}</span>
                  <span className="font-bold text-white truncate block">{expiredStore.ownerName}</span>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px]">{t('auth.oldPlanLabel')}</span>
                  <span className="font-bold text-cyan-400 truncate block">{expiredStore.plan}</span>
                </div>
              </div>
            )}
          </div>

          {/* Messages */}
          {error && (
            <div className="p-3.5 bg-red-500/10 border border-red-500/40 rounded-xl text-red-400 text-xs flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}
          {successMsg && (
            <div className="p-3.5 bg-emerald-500/10 border border-emerald-500/40 rounded-xl text-emerald-400 text-xs flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{successMsg}</span>
            </div>
          )}

          {/* Pricing cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {localizedPlans.map((plan) => {
              const isSelected = selectedPlan === plan.id;
              const priceInfo = getPlanPriceDetails(plan.id, paymentMethod);
              return (
                <div
                  key={plan.id}
                  onClick={() => setSelectedPlan(plan.id)}
                  className={`relative rounded-2xl p-4 flex flex-col justify-between transition-all duration-200 cursor-pointer border ${
                    isSelected
                      ? 'bg-slate-900 border-2 border-cyan-400 shadow-xl shadow-cyan-500/15'
                      : 'bg-slate-950/80 border-slate-800 hover:border-slate-700'
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="text-xs font-black text-white">{plan.name}</span>
                      <span className="text-[10px] font-semibold text-slate-400 bg-slate-800 px-1.5 py-0.5 rounded">
                        {plan.durationLabel}
                      </span>
                    </div>
                    <div className="mb-2 pb-2 border-b border-slate-800">
                      <div dir="ltr" className="inline-flex items-baseline gap-1">
                        <span className="text-xl font-black text-cyan-300 font-mono inline-block">
                          {priceInfo.displayPrice}
                        </span>
                        <span className="text-xs font-bold text-slate-400 font-mono inline-block">
                          {priceInfo.symbol}
                        </span>
                      </div>
                    </div>
                  </div>
                  <button
                    type="button"
                    className={`w-full py-1.5 text-[11px] font-bold rounded-lg cursor-pointer transition-all ${
                      isSelected ? 'bg-cyan-500 text-slate-950 font-black' : 'bg-slate-800 text-slate-300'
                    }`}
                  >
                    {isSelected ? t('auth.selected') : t('auth.choose')}
                  </button>
                </div>
              );
            })}
          </div>

          {/* Currency Switcher & Payment Section */}
          {renderCurrencyAndPaymentSection()}

          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-2 border-t border-slate-800">
            <a
              href={`https://wa.me/${ADMIN_WHATSAPP}`}
              target="_blank"
              rel="noreferrer"
              className="text-xs text-slate-400 hover:text-white flex items-center gap-1.5"
            >
              <Phone className="w-3.5 h-3.5 text-cyan-400" />
              <span>{t('auth.supportWhatsapp')} : <span dir="ltr" className="font-mono">{ADMIN_WHATSAPP_FORMATTED}</span></span>
            </a>

            <button
              type="button"
              onClick={handleLogout}
              className="py-2 px-4 bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white font-medium rounded-xl text-xs flex items-center gap-2 transition-colors cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>{t('auth.logoutChangeAccount')}</span>
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col justify-center items-center p-4 relative overflow-hidden">
      {/* Language Switcher Bar at Top Right */}
      <div className="absolute top-4 right-4 z-20">
        <div className="flex items-center bg-slate-900/90 rounded-xl p-1 border border-slate-700 shadow-xl backdrop-blur">
          <button
            type="button"
            onClick={() => setLanguage('ar')}
            className={`px-2.5 py-1 text-xs font-black rounded-lg transition-all cursor-pointer ${
              language === 'ar'
                ? 'bg-cyan-600 text-white shadow'
                : 'text-slate-400 hover:text-slate-200'
            }`}
            title="العربية (Arabic)"
          >
            ع
          </button>
          <button
            type="button"
            onClick={() => setLanguage('fr')}
            className={`px-2.5 py-1 text-xs font-black rounded-lg transition-all cursor-pointer ${
              language === 'fr'
                ? 'bg-cyan-600 text-white shadow'
                : 'text-slate-400 hover:text-slate-200'
            }`}
            title="Français"
          >
            FR
          </button>
          <button
            type="button"
            onClick={() => setLanguage('en')}
            className={`px-2.5 py-1 text-xs font-black rounded-lg transition-all cursor-pointer ${
              language === 'en'
                ? 'bg-cyan-600 text-white shadow'
                : 'text-slate-400 hover:text-slate-200'
            }`}
            title="English"
          >
            EN
          </button>
        </div>
      </div>

      {/* Background Decorative Glow */}
      <div className="absolute -top-40 -left-40 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute -bottom-40 -right-40 w-96 h-96 bg-blue-600/10 rounded-full blur-3xl pointer-events-none" />

      {/* Auth Card */}
      <div className={`w-full bg-slate-900/90 border border-slate-800 rounded-3xl shadow-2xl backdrop-blur-xl overflow-hidden z-10 animate-fade-in transition-all duration-300 ${
        mode === 'register' ? 'max-w-5xl' : 'max-w-md'
      }`}>
        
        {/* Brand Header */}
        <div className="p-6 bg-gradient-to-b from-slate-900 to-slate-900/40 border-b border-slate-800 text-center space-y-2">
          <div className="w-14 h-14 bg-gradient-to-br from-cyan-500 to-blue-600 rounded-2xl flex items-center justify-center mx-auto shadow-lg shadow-cyan-500/20">
            <Shield className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-xl font-black tracking-wide text-white">
            {t('auth.title')}
          </h1>
          <p className="text-xs text-slate-400">
            {t('auth.subtitle')}
          </p>
        </div>

        {/* Tab Selector */}
        <div className="grid grid-cols-2 bg-slate-950/60 p-1.5 border-b border-slate-800">
          <button
            type="button"
            onClick={() => { setMode('login'); clearMessages(); }}
            className={`py-2.5 text-xs font-bold rounded-xl transition-all ${
              mode === 'login'
                ? 'bg-slate-800 text-white shadow'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            {t('auth.loginTab')}
          </button>
          <button
            type="button"
            onClick={() => { setMode('register'); clearMessages(); }}
            className={`py-2.5 text-xs font-bold rounded-xl transition-all flex items-center justify-center gap-1.5 ${
              mode === 'register'
                ? 'bg-slate-800 text-white shadow'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <Crown className="w-3.5 h-3.5 text-cyan-400" />
            <span>{t('auth.registerTab')}</span>
          </button>
        </div>

        <div className="p-4 sm:p-6">
          {/* Error & Success Feedback */}
          {error && (
            <div className="mb-4 p-3.5 bg-red-500/10 border border-red-500/40 rounded-xl text-red-400 text-xs flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {successMsg && (
            <div className="mb-4 p-3.5 bg-emerald-500/10 border border-emerald-500/40 rounded-xl text-emerald-400 text-xs flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{successMsg}</span>
            </div>
          )}

          {/* 1. LOGIN FORM */}
          {mode === 'login' && (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-slate-300 mb-1.5">
                  {t('auth.emailLabel')}
                </label>
                <div className="relative">
                  <Mail className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-500" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="admin@garagemanager.dz"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-10 pr-4 py-3 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-cyan-500 transition-colors"
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between items-center mb-1.5">
                  <label className="block text-xs font-bold text-slate-300">
                    {t('auth.passwordLabel')}
                  </label>
                  <button
                    type="button"
                    onClick={() => { setMode('forgot'); clearMessages(); }}
                    className="text-xs text-cyan-400 hover:text-cyan-300 transition-colors"
                  >
                    {t('auth.forgotPassword')}
                  </button>
                </div>
                <div className="relative">
                  <Lock className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-500" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-10 pr-10 py-3 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-cyan-500 transition-colors"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3.5 top-3.5 text-slate-500 hover:text-slate-300"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3.5 px-4 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-bold rounded-xl shadow-lg shadow-cyan-500/20 flex items-center justify-center gap-2 transition-all disabled:opacity-50"
              >
                {loading ? (
                  <span>{t('auth.signingIn')}</span>
                ) : (
                  <>
                    <span>{t('auth.signInBtn')}</span>
                    <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>

              {/* Quick Access Options: Store Manager Demo & Guest Buyer */}
              <div className="pt-3 border-t border-slate-800/80 space-y-2">
                <button
                  type="button"
                  onClick={handleManagerDemoAccess}
                  className="w-full py-3 px-4 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-extrabold rounded-xl shadow-lg shadow-blue-600/20 flex items-center justify-center gap-2 transition-all cursor-pointer text-xs sm:text-sm active:scale-95"
                >
                  <Sparkles className="w-4.5 h-4.5 text-blue-200" />
                  <span>{language === 'ar' ? '⚡ تجربة فورية كمدير محل (Mode Démo Magasin)' : '⚡ Accès Démo Immédiat (Gérant Magasin)'}</span>
                </button>

                <button
                  type="button"
                  onClick={handleBuyerAccess}
                  className="w-full py-2.5 px-4 bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 hover:text-white font-bold rounded-xl flex items-center justify-center gap-2 transition-all cursor-pointer text-xs active:scale-95"
                >
                  <ShoppingBag className="w-4 h-4 text-emerald-400" />
                  <span>{t('auth.guestBuyerBtn')}</span>
                </button>

              </div>

              {/* Banner to Switch to Pricing / Register */}
              <div className="pt-1">
                <button
                  type="button"
                  onClick={() => { setMode('register'); clearMessages(); }}
                  className="w-full py-2.5 px-3 bg-slate-950 hover:bg-slate-800 border border-slate-800 rounded-xl text-xs font-bold text-cyan-400 hover:text-cyan-300 flex items-center justify-center gap-2 transition-colors cursor-pointer"
                >
                  <Crown className="w-4 h-4 text-cyan-400" />
                  <span>{t('auth.newStoreDiscoverPlans')}</span>
                </button>
              </div>
            </form>
          )}

          {/* 2. REGISTER FORM & TARIFS / ABONNEMENTS */}
          {mode === 'register' && (
            <div className="space-y-6">
              {/* Tarifs Header */}
              <div className="text-center space-y-2 pb-2">
                <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 text-xs font-bold uppercase tracking-wider">
                  <Crown className="w-3.5 h-3.5 text-cyan-400" />
                  <span>{t('auth.pricingTitle')}</span>
                </div>
                <div className="flex justify-center">
                  <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-extrabold shadow-sm">
                    <Sparkles className="w-4 h-4 text-emerald-400" />
                    <span>{t('auth.freeTrialFullAccess')}</span>
                  </div>
                </div>
                <h2 className="text-lg sm:text-xl font-black text-white">
                  {t('auth.choosePlanForStore')}
                </h2>
                <p className="text-xs text-slate-400 max-w-xl mx-auto">
                  {t('auth.allPlansInclude')}
                </p>
              </div>

              {/* Currency Selector Bar */}
              <div className="flex justify-center">
                <div className="inline-flex bg-slate-950 p-1.5 rounded-2xl border border-slate-800 gap-1.5 shadow-inner">
                  <button
                    type="button"
                    onClick={() => { setPaymentMethod('baridimob'); clearMessages(); }}
                    className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 cursor-pointer ${
                      paymentMethod === 'baridimob'
                        ? 'bg-cyan-600 text-white shadow-md shadow-cyan-500/20'
                        : 'text-slate-400 hover:text-white hover:bg-slate-900'
                    }`}
                  >
                    <span>🇩🇿 DA (Dinar Algérien)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => { setPaymentMethod('crypto'); clearMessages(); }}
                    className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 cursor-pointer ${
                      paymentMethod === 'crypto'
                        ? 'bg-cyan-600 text-white shadow-md shadow-cyan-500/20'
                        : 'text-slate-400 hover:text-white hover:bg-slate-900'
                    }`}
                  >
                    <span>🪙 USDT (Crypto TRC20)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => { setPaymentMethod('stripe'); clearMessages(); }}
                    className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 cursor-pointer ${
                      paymentMethod === 'stripe'
                        ? 'bg-cyan-600 text-white shadow-md shadow-cyan-500/20'
                        : 'text-slate-400 hover:text-white hover:bg-slate-900'
                    }`}
                  >
                    <span>🇪🇺 EUR (Euro - Wise)</span>
                  </button>
                </div>
              </div>

              {/* 4 CARDS GRID */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {localizedPlans.map((plan) => {
                  const isSelected = selectedPlan === plan.id;
                  const priceInfo = getPlanPriceDetails(plan.id, paymentMethod);
                  return (
                    <div
                      key={plan.id}
                      onClick={() => setSelectedPlan(plan.id)}
                      className={`relative rounded-2xl p-4 sm:p-5 flex flex-col justify-between transition-all duration-200 cursor-pointer border ${
                        isSelected
                          ? 'bg-slate-900 border-2 border-cyan-400 shadow-xl shadow-cyan-500/15 ring-2 ring-cyan-500/20'
                          : plan.isPopular
                          ? 'bg-gradient-to-b from-slate-900 to-slate-900/90 border-2 border-cyan-500/80 shadow-lg shadow-cyan-500/10 hover:border-cyan-400'
                          : 'bg-slate-950/80 border-slate-800 hover:border-slate-700 hover:bg-slate-900/60'
                      }`}
                    >
                      {/* Popular Badge */}
                      {plan.isPopular && (
                        <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-0.5 rounded-full bg-gradient-to-r from-cyan-500 to-blue-600 text-white text-[10px] font-black tracking-wide uppercase shadow-md flex items-center gap-1 shrink-0 whitespace-nowrap z-10">
                          <Star className="w-3 h-3 fill-white text-white" />
                          <span>{t('auth.bestOffer')}</span>
                        </div>
                      )}

                      <div>
                        {/* Plan Header */}
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-sm font-black text-white tracking-wide">
                            {plan.name}
                          </span>
                          <span className="text-[10px] font-semibold text-slate-400 bg-slate-800/80 px-2 py-0.5 rounded-md">
                            {plan.durationLabel}
                          </span>
                        </div>

                        {/* Price */}
                        <div className="mb-3 pb-3 border-b border-slate-800/80">
                          <div dir="ltr" className="inline-flex items-baseline gap-1">
                            <span className="text-2xl font-black text-cyan-300 tracking-tight font-mono inline-block">
                              {priceInfo.displayPrice}
                            </span>
                            <span className="text-xs font-bold text-slate-300 font-mono inline-block">{priceInfo.symbol}</span>
                          </div>
                          <div className="flex items-center justify-between mt-1">
                            <span className="text-[11px] font-semibold text-slate-400">
                              <span dir="ltr" className="text-white font-bold font-mono inline-block">{priceInfo.monthlySub}</span> {t('auth.perMonth')}
                            </span>
                            {plan.badge && (
                              <span className="text-[10px] font-extrabold text-emerald-400 bg-emerald-500/15 border border-emerald-500/30 px-1.5 py-0.5 rounded-full">
                                {plan.badge}
                              </span>
                            )}
                          </div>
                        </div>

                        {/* Features */}
                        <ul className="space-y-2 mb-4 text-xs text-slate-300">
                          {plan.features.map((feat, idx) => (
                            <li key={idx} className="flex items-start gap-1.5 leading-tight text-[11px]">
                              <Check className="w-3.5 h-3.5 text-cyan-400 shrink-0 mt-0.5" />
                              <span>{feat}</span>
                            </li>
                          ))}
                        </ul>
                      </div>

                      {/* Select Button */}
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedPlan(plan.id);
                        }}
                        className={`w-full py-2.5 px-3 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 transition-all ${
                          isSelected
                            ? 'bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-black shadow-md shadow-cyan-500/20'
                            : 'bg-slate-800 hover:bg-slate-700 text-white border border-slate-700'
                        }`}
                      >
                        {isSelected ? (
                          <>
                            <CheckCircle2 className="w-4 h-4 text-slate-950" />
                            <span>{t('auth.planSelected')}</span>
                          </>
                        ) : (
                          <span>{t('auth.chooseThisPlan')}</span>
                        )}
                      </button>
                    </div>
                  );
                })}
              </div>

              {/* FORM FIELDS CONTAINER */}
              <div className="bg-slate-950/60 border border-slate-800/90 rounded-2xl p-4 sm:p-6 space-y-6">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800 pb-3">
                  <div className="flex items-center gap-2">
                    <Building2 className="w-5 h-5 text-cyan-400" />
                    <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                      {t('auth.createStoreTitle')}
                    </h3>
                  </div>
                  <div className="text-xs bg-slate-900 border border-slate-700 text-cyan-300 px-3 py-1 rounded-full font-bold flex items-center gap-1.5 shrink-0 self-start sm:self-auto">
                    <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
                    <span>
                      {t('auth.selectedPlanLabel')} {activePlan.name} (<span dir="ltr" className="inline-block font-mono font-black">{getPlanPriceDetails(activePlan.id, paymentMethod).fullFormatted}</span> / {activePlan.durationLabel})
                    </span>
                  </div>
                </div>

                <form onSubmit={handleRegister} className="space-y-4">
                  <div>
                    <label className="block text-xs font-bold text-slate-300 mb-1">
                      {t('auth.storeNameLabel')}
                    </label>
                    <div className="relative">
                      <Building2 className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-500" />
                      <input
                        type="text"
                        required
                        value={companyName}
                        onChange={(e) => setCompanyName(e.target.value)}
                        placeholder="Pièces Auto El Djazaïr"
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-cyan-500"
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-bold text-slate-300 mb-1">
                        {t('auth.ownerNameLabel')}
                      </label>
                      <div className="relative">
                        <User className="w-4 h-4 absolute left-3 top-3 text-slate-500" />
                        <input
                          type="text"
                          required
                          value={ownerName}
                          onChange={(e) => setOwnerName(e.target.value)}
                          placeholder="Karim Amrani"
                          className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-2.5 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-cyan-500"
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-300 mb-1">
                        {t('auth.phoneLabel')}
                      </label>
                      <div className="relative">
                        <Phone className="w-4 h-4 absolute left-3 top-3 text-slate-500" />
                        <input
                          type="tel"
                          required
                          value={phone}
                          onChange={(e) => setPhone(e.target.value)}
                          placeholder="0550 12 34 56"
                          className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-2.5 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-cyan-500"
                        />
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-bold text-slate-300 mb-1">
                        {t('auth.emailLabel')}
                      </label>
                      <div className="relative">
                        <Mail className="w-4 h-4 absolute left-3.5 top-3 text-slate-500" />
                        <input
                          type="email"
                          required
                          value={email}
                          onChange={(e) => setEmail(e.target.value)}
                          placeholder="contact@magasin.dz"
                          className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-cyan-500"
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-xs font-bold text-slate-300 mb-1">
                        {t('auth.passwordMinLength')}
                      </label>
                      <div className="relative">
                        <Lock className="w-4 h-4 absolute left-3.5 top-3 text-slate-500" />
                        <input
                          type="password"
                          required
                          value={password}
                          onChange={(e) => setPassword(e.target.value)}
                          placeholder="••••••••"
                          className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-cyan-500"
                        />
                      </div>
                    </div>
                  </div>

                  {/* 7 Days Free Trial Banner */}
                  <div className="bg-gradient-to-r from-cyan-950/80 to-blue-950/80 border border-cyan-500/30 rounded-xl p-4 space-y-2">
                    <div className="flex items-center gap-2">
                      <div className="p-1.5 bg-cyan-500/20 text-cyan-400 rounded-lg">
                        <Sparkles className="w-4 h-4" />
                      </div>
                      <div>
                        <span className="text-xs font-bold text-white uppercase tracking-wider block">
                          {t('auth.freeTrial7Days')}
                        </span>
                        <span className="text-[11px] text-cyan-300">
                          {t('auth.freeTrialNoCard')}
                        </span>
                      </div>
                    </div>
                    <p className="text-[11px] text-slate-300 leading-relaxed pt-1 border-t border-slate-800/80">
                      {t('auth.freeTrialEnjoy')}
                    </p>
                  </div>

                  <button
                    type="submit"
                    disabled={loading}
                    className="w-full py-3.5 px-4 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-bold rounded-xl shadow-lg shadow-cyan-500/20 flex items-center justify-center gap-2 transition-all disabled:opacity-50 text-sm cursor-pointer"
                  >
                    {loading ? (
                      <span>{t('auth.creatingStore')}</span>
                    ) : (
                      <>
                        <Sparkles className="w-4 h-4" />
                        <span>
                          {t('auth.createStoreBtn')}
                        </span>
                      </>
                    )}
                  </button>
                </form>

                {/* Direct Payment & WhatsApp Activation Box (Optional / Immediate) */}
                <div className="pt-4 border-t border-slate-800 space-y-3">
                  <div className="text-center">
                    <span className="text-xs font-black text-slate-400 uppercase tracking-wider">
                      {t('auth.orDirectPayment')}
                    </span>
                  </div>
                  {renderCurrencyAndPaymentSection()}
                </div>
              </div>
            </div>
          )}

          {/* 3. FORGOT PASSWORD FORM */}
          {mode === 'forgot' && (
            <form onSubmit={handleForgot} className="space-y-4">
              <div className="text-center space-y-1 mb-2">
                <h3 className="text-base font-bold text-white">
                  {t('auth.resetPasswordTitle')}
                </h3>
                <p className="text-xs text-slate-400">
                  {t('auth.resetPasswordDesc')}
                </p>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-300 mb-1.5">
                  {t('auth.emailLabel')}
                </label>
                <div className="relative">
                  <Mail className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-500" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="email@magasin.dz"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-10 pr-4 py-3 text-sm text-white placeholder-slate-600 focus:outline-none focus:border-cyan-500"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 px-4 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-bold rounded-xl shadow-lg shadow-cyan-500/20 flex items-center justify-center gap-2 transition-all disabled:opacity-50"
              >
                {loading ? (
                  <span>{t('auth.sendingResetLink')}</span>
                ) : (
                  <span>{t('auth.sendResetLink')}</span>
                )}
              </button>

              <div className="text-center pt-2">
                <button
                  type="button"
                  onClick={() => { setMode('login'); clearMessages(); }}
                  className="text-xs text-slate-400 hover:text-white transition-colors"
                >
                  {t('auth.backToLogin')}
                </button>
              </div>
            </form>
          )}
        </div>

        {/* Footer Info */}
        <div className="bg-slate-950/80 px-6 py-4 border-t border-slate-800 flex flex-col sm:flex-row items-center justify-between gap-2 text-[11px] text-slate-500">
          <span>&copy; 2026 Garage Manager DZ</span>
          <button
            type="button"
            onClick={() => {
              setMode('login');
              setEmail('');
              setPassword('');
              clearMessages();
              setSuccessMsg(t('auth.superAdminHint'));
            }}
            className="text-xs text-slate-500 hover:text-slate-300 underline transition-colors"
          >
            {t('auth.superAdminLink')}
          </button>
          <span>SaaS Cloud Multi-Boutiques</span>
        </div>
      </div>
    </div>
  );
};
