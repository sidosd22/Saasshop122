export type UserRole =
  | 'super_admin'
  | 'admin'
  | 'Manager'
  | 'Cashier'
  | 'Sales'
  | 'Stock Manager'
  | 'employee'
  | 'vendeur'
  | 'acheteur';

export type EmployeeRole = 'Manager' | 'Cashier' | 'Sales' | 'Stock Manager';

export interface Employee {
  id: string;
  uid: string;
  storeId: string;
  name: string;
  username: string;
  email: string;
  password?: string;
  phone: string;
  role: EmployeeRole;
  status: 'active' | 'inactive';
  createdAt: string;
}

export interface User {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  avatar?: string;
  isBuyerGuest?: boolean;
}

export interface Category {
  id: string;
  name: string;
  code: string;
  description?: string;
}

export interface Brand {
  id: string;
  name: string;
  logoUrl?: string;
  origin?: string;
}

export type ActiveTab =
  | 'dashboard'
  | 'pos'
  | 'stock'
  | 'categories'
  | 'sales'
  | 'purchases'
  | 'customers'
  | 'suppliers'
  | 'cash'
  | 'movements'
  | 'barcodes'
  | 'reports'
  | 'marketplace'
  | 'marketplace-gros'
  | 'orders-history'
  | 'profile';

export interface AutoPart {
  id: string;
  name: string;
  referenceOEM: string;
  barcode: string;
  categoryId: string;
  categoryName?: string;
  brandId: string;
  brandName?: string;
  compatibleModels?: string[];
  compatibleVehicles?: string[];
  purchasePrice: number;
  sellingPriceRetail?: number;
  sellingPriceWholesale?: number;
  sellingPrice?: number;
  stockQuantity: number;
  minStockAlert: number;
  locationShelf?: string;
  shelfLocation?: string;
  location?: string;
  notes?: string;
  unit?: string;
  description?: string;
  imageUrl?: string;
  isPublishedToMarketplace?: boolean;
  storeId?: string;
  storeName?: string;
  storePhone?: string;
  storePlan?: string;
  regionalHubId?: string;
  regionalHubName?: string;
  createdAt?: string;
  updatedAt?: string;
}

export interface Customer {
  id: string;
  name: string;
  phone: string;
  email?: string;
  address?: string;
  city?: string;
  type: 'particulier' | 'garage' | 'revendeur';
  debt: number;
  totalPurchases: number;
  createdAt: string;
}

export interface Supplier {
  id: string;
  companyName: string;
  contactPerson: string;
  phone: string;
  email?: string;
  address?: string;
  city?: string;
  debt: number;
  createdAt: string;
}

export interface SaleItem {
  partId: string;
  partName: string;
  referenceOEM: string;
  barcode: string;
  unitPrice: number;
  purchasePrice: number;
  quantity: number;
  discount: number;
  totalPrice: number;
}

export type PaymentMethod = 'especes' | 'cheque' | 'virement_ccp' | 'credit';

export interface Sale {
  id: string;
  invoiceNumber: string;
  date: string;
  customerId?: string;
  customerName: string;
  items: SaleItem[];
  subtotal: number;
  discountTotal: number;
  totalAmount: number;
  paidAmount: number;
  dueAmount: number;
  paymentMethod: PaymentMethod;
  status: 'payee' | 'partielle' | 'credit' | 'annulee';
  createdByUserId: string;
  createdByName: string;
  notes?: string;
}

export interface PurchaseItem {
  partId: string;
  partName: string;
  referenceOEM: string;
  unitPurchasePrice: number;
  sellingPriceRetail: number;
  quantity: number;
  totalPrice: number;
}

export interface Purchase {
  id: string;
  purchaseNumber: string;
  date: string;
  supplierId: string;
  supplierName: string;
  items: PurchaseItem[];
  totalAmount: number;
  paidAmount: number;
  dueAmount: number;
  status: 'recue' | 'en_attente' | 'partielle';
  createdByUserId: string;
  notes?: string;
}

export interface CustomerReturn {
  id: string;
  returnNumber: string;
  saleId: string;
  date: string;
  customerId?: string;
  customerName: string;
  items: {
    partId: string;
    partName: string;
    quantity: number;
    unitPrice: number;
    totalAmount: number;
    reason: string;
  }[];
  totalRefund: number;
  refundMethod: PaymentMethod;
  createdByUserId: string;
}

export interface StockMovement {
  id: string;
  partId: string;
  partName: string;
  referenceOEM: string;
  type: 'entree_achat' | 'sortie_vente' | 'retour_client' | 'retour_fournisseur' | 'ajustement_inventaire' | 'perte_casse';
  quantityChange: number;
  previousStock: number;
  newStock: number;
  date: string;
  referenceDoc?: string;
  performedBy: string;
  notes?: string;
}

export interface CashTransaction {
  id: string;
  date: string;
  type: 'entree_vente' | 'reglement_client' | 'fond_caisses' | 'depense' | 'paiement_fournisseur' | 'retrait';
  category: string;
  amount: number;
  description: string;
  relatedDocRef?: string;
  performedBy: string;
}

export interface CurrencyOption {
  code: string;
  symbol: string;
  countryFr: string;
  countryAr: string;
  labelFr: string;
  labelAr: string;
}

export const SUPPORTED_CURRENCIES: CurrencyOption[] = [
  { code: 'DZD', symbol: 'DA', countryFr: 'Algérie', countryAr: 'الجزائر', labelFr: 'Dinar Algérien (DA / DZD)', labelAr: 'دينار جزائري (DA / د.ج)' },
  { code: 'MAD', symbol: 'MAD', countryFr: 'Maroc', countryAr: 'المغرب', labelFr: 'Dirham Marocain (MAD)', labelAr: 'درهم مغربي (MAD)' },
  { code: 'TND', symbol: 'TND', countryFr: 'Tunisie', countryAr: 'تونس', labelFr: 'Dinar Tunisien (TND)', labelAr: 'دينار تونسي (TND)' },
  { code: 'LYD', symbol: 'LYD', countryFr: 'Libye', countryAr: 'ليبيا', labelFr: 'Dinar Libyen (LYD)', labelAr: 'دينار ليبي (LYD)' },
  { code: 'MRU', symbol: 'MRU', countryFr: 'Mauritanie', countryAr: 'موريتانيا', labelFr: 'Ouguiya Mauritanienne (MRU)', labelAr: 'أوقية موريتانية (MRU)' },
  { code: 'EGP', symbol: 'EGP', countryFr: 'Égypte', countryAr: 'مصر', labelFr: 'Livre Égyptienne (EGP)', labelAr: 'جنيه مصري (EGP)' },
  { code: 'SAR', symbol: 'SAR', countryFr: 'Arabie Saoudite', countryAr: 'السعودية', labelFr: 'Riyal Saoudien (SAR)', labelAr: 'ريال سعودي (SAR)' },
  { code: 'EUR', symbol: '€', countryFr: 'Europe', countryAr: 'أوروبا', labelFr: 'Euro (€ / EUR)', labelAr: 'يورو (€)' },
  { code: 'USD', symbol: '$', countryFr: 'États-Unis', countryAr: 'أمريكا', labelFr: 'Dollar US ($ / USD)', labelAr: 'دولار أمريكي ($)' },
];

export interface RegionalMarketHub {
  countryCode: string;
  countryNameFr: string;
  countryNameAr: string;
  hubs: {
    id: string;
    nameFr: string;
    nameAr: string;
    cityFr: string;
    cityAr: string;
  }[];
}

export const NORTH_AFRICAN_HUBS: RegionalMarketHub[] = [
  {
    countryCode: 'DZD',
    countryNameFr: 'Algérie',
    countryNameAr: 'الجزائر',
    hubs: [
      { id: 'ain_mlila', nameFr: 'Aïn M\'lila (Marché Gros)', nameAr: 'عين مليلة (سوق الجملة)', cityFr: 'Oum El Bouaghi', cityAr: 'أم البواقي' },
      { id: 'el_eulma', nameFr: 'El Eulma (Sétif - Rue Dubaï)', nameAr: 'العلمة (شارع دبي)', cityFr: 'Sétif', cityAr: 'سطيف' },
      { id: 'rouiba', nameFr: 'Rouïba (Zone Industrielle Auto)', nameAr: 'الرويبة (المنطقة الصناعية)', cityFr: 'Alger', cityAr: 'الجزائر العاصمة' },
      { id: 'oran', nameFr: 'Oran (El Kerma - Pièces Auto)', nameAr: 'وهران (الكرمة - قطع الغيار)', cityFr: 'Oran', cityAr: 'وهران' },
    ],
  },
  {
    countryCode: 'MAD',
    countryNameFr: 'Maroc',
    countryNameAr: 'المغرب',
    hubs: [
      { id: 'casablanca_bouchentouf', nameFr: 'Casablanca (Bouchentouf / Derb Omar)', nameAr: 'الدار البيضاء (بوشنتوف / درب عمر)', cityFr: 'Casablanca', cityAr: 'الدار البيضاء' },
      { id: 'casablanca_salmia', nameFr: 'Casablanca (Lalla Salmia Auto)', nameAr: 'الدار البيضاء (السالمية)', cityFr: 'Casablanca', cityAr: 'الدار البيضاء' },
      { id: 'tanger', nameFr: 'Tanger (Zone Franche / Port Tanger Med)', nameAr: 'طنجة (المنطقة الحرة)', cityFr: 'Tanger', cityAr: 'طنجة' },
    ],
  },
  {
    countryCode: 'TND',
    countryNameFr: 'Tunisie',
    countryNameAr: 'تونس',
    hubs: [
      { id: 'nahj_zarkoun', nameFr: 'Tunis (Rue Zarkoun / Centre Ville)', nameAr: 'نهج زرقون (تونس العاصمة)', cityFr: 'Tunis', cityAr: 'تونس' },
      { id: 'hai_khadhra', nameFr: 'Tunis (Cité El Khadra Auto)', nameAr: 'حي الخضراء (تونس)', cityFr: 'Tunis', cityAr: 'تونس' },
      { id: 'sfax', nameFr: 'Sfax (Route de Gabès / Zone Ind)', nameAr: 'صفاقس (طريق قابس)', cityFr: 'Sfax', cityAr: 'صفاقس' },
    ],
  },
  {
    countryCode: 'LYD',
    countryNameFr: 'Libye',
    countryNameAr: 'ليبيا',
    hubs: [
      { id: 'tripoli_krimia', nameFr: 'Tripoli (El Krimia Marché Gros)', nameAr: 'طرابلس (الكريمية - سوق الجملة)', cityFr: 'Tripoli', cityAr: 'طرابلس' },
      { id: 'benghazi', nameFr: 'Benghazi (Zone Ind Fuwayhat)', nameAr: 'بنغازي (الفويحات / المنطقة الصناعية)', cityFr: 'Benghazi', cityAr: 'بنغازي' },
    ],
  },
  {
    countryCode: 'EGP',
    countryNameFr: 'Égypte',
    countryNameAr: 'مصر',
    hubs: [
      { id: 'tawfikia', nameFr: 'Le Caire (El Tawfikia Auto)', nameAr: 'القاهرة (التوفيقية - وسط البلد)', cityFr: 'Le Caire', cityAr: 'القاهرة' },
      { id: 'wakalat_balah', nameFr: 'Le Caire (Wakalat Al Balah)', nameAr: 'القاهرة (وكالة البلح)', cityFr: 'Le Caire', cityAr: 'القاهرة' },
      { id: 'alexandria', nameFr: 'Alexandrie (El Labban / Kom El Dikka)', nameAr: 'الإسكندرية (اللبان / كوم الدكة)', cityFr: 'Alexandrie', cityAr: 'الإسكندرية' },
    ],
  },
];

export interface StoreSettings {
  storeName: string;
  address: string;
  city: string;
  phone: string;
  email: string;
  rcNumber: string;
  nifNumber: string;
  nisNumber: string;
  currencySymbol: string;
  countryCode?: string;
  regionalHubId?: string;
  regionalHubName?: string;
  lowStockThresholdDefault: number;
  supabaseUrl?: string;
  supabaseAnonKey?: string;
  isSupabaseConnected?: boolean;
  emailNotificationsEnabled?: boolean;
  emailNotificationRecipient?: string;
  emailNotificationProvider?: 'mock_nodemailer' | 'nodemailer';
  whatsappContact?: string;
  bariidiMobNumber?: string;
  binanceAddress?: string;
}

export interface EmailNotificationLog {
  id: string;
  partId: string;
  partName: string;
  referenceOEM: string;
  stockQuantity: number;
  minStockAlert: number;
  recipientEmail: string;
  subject: string;
  htmlBody: string;
  sentAt: string;
  status: 'sent' | 'failed' | 'simulated';
  provider: 'mock_nodemailer' | 'nodemailer';
  triggerSource: 'vente_pos' | 'ajustement_stock' | 'modification_piece' | 'verification_manuelle';
}

export type StoreStatus = 'active' | 'suspended' | 'expired';

// ============= MARKETPLACE GROS (WHOLESALE) TYPES =============

export type MarketplaceOrderType = 'wholesale' | 'retail';

export type PaymentMethodMarketplace = 'baridi_mob' | 'binance' | 'wire_transfer';

export type OrderStatus = 'pending' | 'payment_pending' | 'confirmed' | 'shipped' | 'delivered' | 'cancelled';

export interface MarketplaceOrderItem {
  partId: string;
  partName: string;
  referenceOEM: string;
  barcode: string;
  quantity: number;
  unitPrice: number;
  totalPrice: number;
  sellerStoreId: string;
  sellerStoreName: string;
}

export interface MarketplaceOrder {
  id: string;
  orderNumber: string;
  type: MarketplaceOrderType;
  status: OrderStatus;
  
  // Buyer Info
  buyerStoreId: string;
  buyerStoreName: string;
  buyerContactName: string;
  buyerPhone: string;
  buyerEmail: string;
  buyerAddress: string;
  buyerCity: string;
  
  // Order Details
  items: MarketplaceOrderItem[];
  subtotal: number;
  totalAmount: number;
  currency: string;
  
  // Payment Info
  paymentMethod: PaymentMethodMarketplace;
  bariidiMobReceipt?: string;
  binanceAddress?: string;
  binanceTransactionHash?: string;
  paymentProofUrl?: string;
  paymentConfirmedAt?: string;
  paymentConfirmedBy?: string;
  
  // Shipping
  shippingMethod?: string;
  trackingNumber?: string;
  estimatedDelivery?: string;
  
  // Timestamps
  createdAt: string;
  updatedAt: string;
  
  // Admin Notes
  adminNotes?: string;
}

export interface MarketplaceGrosProduct extends AutoPart {
  sellerStoreId: string;
  sellerStoreName: string;
  minWholesaleQuantity?: number;
  isAvailableForWholesale: boolean;
}
