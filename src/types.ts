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
  | 'mechanics'
  | 'mechanic_dashboard';

export interface AutoPart {
  id: string;
  name: string;
  referenceOEM: string;
  barcode: string;
  categoryId: string;
  categoryName?: string;
  brandId: string;
  brandName?: string;
  compatibleModels?: string[]; // e.g. ["Renault Symbol 1.2", "Dacia Logan 1.4", "Clio 2"]
  compatibleVehicles?: string[]; // Alias pour compatibilité véhicules
  purchasePrice: number; // in DZD
  sellingPriceRetail?: number; // Prix détail en DZD
  sellingPriceWholesale?: number; // Prix gros en DZD
  sellingPrice?: number;
  stockQuantity: number;
  minStockAlert: number;
  locationShelf?: string; // e.g. "Rayon A-04"
  shelfLocation?: string; // Alias pour emplacement rayon
  location?: string;
  notes?: string;
  unit?: string; // e.g. "Pièce", "Jeu", "Kit", "Litre"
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
  city?: string; // e.g. "Alger", "Oran", "Sétif"
  type: 'particulier' | 'garage' | 'revendeur';
  debt: number; // Solde dû en DZD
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
  debt: number; // Somme qu'on doit au fournisseur
  createdAt: string;
}

export interface SaleItem {
  partId: string;
  partName: string;
  referenceOEM: string;
  barcode: string;
  unitPrice: number; // DZD
  purchasePrice: number; // for profit calculation
  quantity: number;
  discount: number; // DZD or percentage
  totalPrice: number;
}

export type PaymentMethod = 'especes' | 'cheque' | 'virement_ccp' | 'credit';

export interface Sale {
  id: string;
  invoiceNumber: string; // e.g. "FAC-2026-001"
  date: string;
  customerId?: string;
  customerName: string;
  items: SaleItem[];
  subtotal: number;
  discountTotal: number;
  totalAmount: number; // Total Net à Payer
  paidAmount: number; // Amount paid now
  dueAmount: number; // Credit / Debt remaining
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
  purchaseNumber: string; // e.g. "ACH-2026-042"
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
  quantityChange: number; // + or -
  previousStock: number;
  newStock: number;
  date: string;
  referenceDoc?: string; // e.g. FAC-2026-001
  performedBy: string;
  notes?: string;
}

export interface CashTransaction {
  id: string;
  date: string;
  type: 'entree_vente' | 'reglement_client' | 'fond_caisses' | 'depense' | 'paiement_fournisseur' | 'retrait';
  category: string; // e.g. "Vente Directe", "Règlement Client", "Loyer", "Électricité", "Salaire"
  amount: number; // positive or negative
  description: string;
  relatedDocRef?: string;
  performedBy: string;
}

export interface CurrencyOption {
  code: string;
  symbol: string;
  countryFr: string;
  countryAr: string;
  countryEn?: string;
  labelFr: string;
  labelAr: string;
  labelEn?: string;
}

export const SUPPORTED_CURRENCIES: CurrencyOption[] = [
  { code: 'DZD', symbol: 'DA', countryFr: 'Algérie', countryAr: 'الجزائر', countryEn: 'Algeria', labelFr: 'Dinar Algérien (DA / DZD)', labelAr: 'دينار جزائري (DA / د.ج)', labelEn: 'Algerian Dinar (DA / DZD)' },
  { code: 'MAD', symbol: 'MAD', countryFr: 'Maroc', countryAr: 'المغرب', countryEn: 'Morocco', labelFr: 'Dirham Marocain (MAD)', labelAr: 'درهم مغربي (MAD)', labelEn: 'Moroccan Dirham (MAD)' },
  { code: 'TND', symbol: 'TND', countryFr: 'Tunisie', countryAr: 'تونس', countryEn: 'Tunisia', labelFr: 'Dinar Tunisien (TND)', labelAr: 'دينار تونسي (TND)', labelEn: 'Tunisian Dinar (TND)' },
  { code: 'LYD', symbol: 'LYD', countryFr: 'Libye', countryAr: 'ليبيا', countryEn: 'Libya', labelFr: 'Dinar Libyen (LYD)', labelAr: 'دينار ليبي (LYD)', labelEn: 'Libyan Dinar (LYD)' },
  { code: 'MRU', symbol: 'MRU', countryFr: 'Mauritanie', countryAr: 'موريتانيا', countryEn: 'Mauritania', labelFr: 'Ouguiya Mauritanienne (MRU)', labelAr: 'أوقية موريتانية (MRU)', labelEn: 'Mauritanian Ouguiya (MRU)' },
  { code: 'EGP', symbol: 'EGP', countryFr: 'Égypte', countryAr: 'مصر', countryEn: 'Egypt', labelFr: 'Livre Égyptienne (EGP)', labelAr: 'جنيه مصري (EGP)', labelEn: 'Egyptian Pound (EGP)' },
  { code: 'SAR', symbol: 'SAR', countryFr: 'Arabie Saoudite', countryAr: 'السعودية', countryEn: 'Saudi Arabia', labelFr: 'Riyal Saoudien (SAR)', labelAr: 'ريال سعودي (SAR)', labelEn: 'Saudi Riyal (SAR)' },
  { code: 'EUR', symbol: '€', countryFr: 'Europe', countryAr: 'أوروبا', countryEn: 'Europe', labelFr: 'Euro (€ / EUR)', labelAr: 'يورو (€)', labelEn: 'Euro (€ / EUR)' },
  { code: 'USD', symbol: '$', countryFr: 'États-Unis', countryAr: 'أمريكا', countryEn: 'United States', labelFr: 'Dollar US ($ / USD)', labelAr: 'دولار أمريكي ($)', labelEn: 'US Dollar ($ / USD)' },
];

export interface RegionalMarketHub {
  countryCode: string;
  countryNameFr: string;
  countryNameAr: string;
  countryNameEn?: string;
  hubs: {
    id: string;
    nameFr: string;
    nameAr: string;
    nameEn?: string;
    cityFr: string;
    cityAr: string;
    cityEn?: string;
  }[];
}

export const NORTH_AFRICAN_HUBS: RegionalMarketHub[] = [
  {
    countryCode: 'DZD',
    countryNameFr: 'Algérie',
    countryNameAr: 'الجزائر',
    countryNameEn: 'Algeria',
    hubs: [
      { id: 'ain_mlila', nameFr: 'Aïn M\'lila (Marché Gros)', nameAr: 'عين مليلة (سوق الجملة)', nameEn: 'Aïn M\'lila (Wholesale Market)', cityFr: 'Oum El Bouaghi', cityAr: 'أم البواقي', cityEn: 'Oum El Bouaghi' },
      { id: 'el_eulma', nameFr: 'El Eulma (Sétif - Rue Dubaï)', nameAr: 'العلمة (شارع دبي)', nameEn: 'El Eulma (Dubai Street)', cityFr: 'Sétif', cityAr: 'سطيف', cityEn: 'Sétif' },
      { id: 'rouiba', nameFr: 'Rouïba (Zone Industrielle Auto)', nameAr: 'الرويبة (المنطقة الصناعية)', nameEn: 'Rouïba (Auto Industrial Zone)', cityFr: 'Alger', cityAr: 'الجزائر العاصمة', cityEn: 'Algiers' },
      { id: 'oran', nameFr: 'Oran (El Kerma - Pièces Auto)', nameAr: 'وهران (الكرمة - قطع الغيار)', nameEn: 'Oran (El Kerma Auto Parts)', cityFr: 'Oran', cityAr: 'وهران', cityEn: 'Oran' },
    ],
  },
  {
    countryCode: 'MAD',
    countryNameFr: 'Maroc',
    countryNameAr: 'المغرب',
    countryNameEn: 'Morocco',
    hubs: [
      { id: 'casablanca_bouchentouf', nameFr: 'Casablanca (Bouchentouf / Derb Omar)', nameAr: 'الدار البيضاء (بوشنتوف / درب عمر)', nameEn: 'Casablanca (Bouchentouf / Derb Omar)', cityFr: 'Casablanca', cityAr: 'الدار البيضاء', cityEn: 'Casablanca' },
      { id: 'casablanca_salmia', nameFr: 'Casablanca (Lalla Salmia Auto)', nameAr: 'الدار البيضاء (السالمية)', nameEn: 'Casablanca (Lalla Salmia Auto)', cityFr: 'Casablanca', cityAr: 'الدار البيضاء', cityEn: 'Casablanca' },
      { id: 'tanger', nameFr: 'Tanger (Zone Franche / Port Tanger Med)', nameAr: 'طنجة (المنطقة الحرة)', nameEn: 'Tangier (Free Zone / Tanger Med Port)', cityFr: 'Tanger', cityAr: 'طنجة', cityEn: 'Tangier' },
    ],
  },
  {
    countryCode: 'TND',
    countryNameFr: 'Tunisie',
    countryNameAr: 'تونس',
    countryNameEn: 'Tunisia',
    hubs: [
      { id: 'nahj_zarkoun', nameFr: 'Tunis (Rue Zarkoun / Centre Ville)', nameAr: 'نهج زرقون (تونس العاصمة)', nameEn: 'Tunis (Rue Zarkoun / Downtown)', cityFr: 'Tunis', cityAr: 'تونس', cityEn: 'Tunis' },
      { id: 'hai_khadhra', nameFr: 'Tunis (Cité El Khadra Auto)', nameAr: 'حي الخضراء (تونس)', nameEn: 'Tunis (Cité El Khadra Auto)', cityFr: 'Tunis', cityAr: 'تونس', cityEn: 'Tunis' },
      { id: 'sfax', nameFr: 'Sfax (Route de Gabès / Zone Ind)', nameAr: 'صفاقس (طريق قابس)', nameEn: 'Sfax (Route de Gabès / Ind Zone)', cityFr: 'Sfax', cityAr: 'صفاقس', cityEn: 'Sfax' },
    ],
  },
  {
    countryCode: 'LYD',
    countryNameFr: 'Libye',
    countryNameAr: 'ليبيا',
    countryNameEn: 'Libya',
    hubs: [
      { id: 'tripoli_krimia', nameFr: 'Tripoli (El Krimia Marché Gros)', nameAr: 'طرابلس (الكريمية - سوق الجملة)', nameEn: 'Tripoli (El Krimia Wholesale Market)', cityFr: 'Tripoli', cityAr: 'طرابلس', cityEn: 'Tripoli' },
      { id: 'benghazi', nameFr: 'Benghazi (Zone Ind Fuwayhat)', nameAr: 'بنغازي (الفويحات / المنطقة الصناعية)', nameEn: 'Benghazi (Fuwayhat Industrial Zone)', cityFr: 'Benghazi', cityAr: 'بنغازي', cityEn: 'Benghazi' },
    ],
  },
  {
    countryCode: 'EGP',
    countryNameFr: 'Égypte',
    countryNameAr: 'مصر',
    countryNameEn: 'Egypt',
    hubs: [
      { id: 'tawfikia', nameFr: 'Le Caire (El Tawfikia Auto)', nameAr: 'القاهرة (التوفيقية - وسط البلد)', nameEn: 'Cairo (El Tawfikia Downtown Auto)', cityFr: 'Le Caire', cityAr: 'القاهرة', cityEn: 'Cairo' },
      { id: 'wakalat_balah', nameFr: 'Le Caire (Wakalat Al Balah)', nameAr: 'القاهرة (وكالة البلح)', nameEn: 'Cairo (Wakalat Al Balah)', cityFr: 'Le Caire', cityAr: 'القاهرة', cityEn: 'Cairo' },
      { id: 'alexandria', nameFr: 'Alexandrie (El Labban / Kom El Dikka)', nameAr: 'الإسكندرية (اللبان / كوم الدكة)', nameEn: 'Alexandria (El Labban / Kom El Dikka)', cityFr: 'Alexandrie', cityAr: 'الإسكندرية', cityEn: 'Alexandria' },
    ],
  },
];

export interface StoreSettings {
  storeName: string;
  address: string;
  city: string;
  phone: string;
  email: string;
  rcNumber: string; // Registre du Commerce
  nifNumber: string; // Numéro d'Identification Fiscale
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

export interface PartVisualAnalysisResult {
  partType: string;
  partTypeAr?: string;
  detectedBrand: string;
  oemReference: string;
  otherReferences?: string[];
  compatibleVehicles: string[];
  keywords: string[];
  summary: string;
  confidence: number;
}

export type MarketplaceOrderStatus =
  | 'pending'
  | 'accepted'
  | 'rejected'
  | 'dispatched'
  | 'delivered'
  | 'cancelled';

export type MarketplaceDeliveryMethod =
  | 'yalidine'
  | 'zr_express'
  | 'kazi_tour'
  | 'hub_pickup'
  | 'personal_delivery';

export type MarketplacePaymentMethod =
  | 'cod'
  | 'baridimob'
  | 'usdt'
  | 'virement_ccp'
  | 'especes';

export interface MarketplaceOrderItem {
  partId: string;
  partName: string;
  referenceOEM: string;
  brandName?: string;
  unitPrice: number;
  quantity: number;
  totalPrice: number;
  imageUrl?: string;
  compatibleModels?: string[];
}

export interface MarketplaceOrder {
  id: string;
  orderNumber: string;
  buyerId: string;
  buyerStoreName: string;
  buyerPhone: string;
  buyerEmail?: string;
  buyerWilaya: string;
  buyerCommune?: string;
  buyerAddress: string;
  sellerStoreId: string;
  sellerStoreName: string;
  sellerPhone: string;
  sellerHubId?: string;
  sellerHubName?: string;
  items: MarketplaceOrderItem[];
  itemCount: number;
  subtotal: number;
  shippingFee: number;
  totalAmount: number;
  currency: string;
  deliveryMethod: MarketplaceDeliveryMethod;
  paymentMethod: MarketplacePaymentMethod;
  paymentReceiptUrl?: string;
  status: MarketplaceOrderStatus;
  rejectionReason?: string;
  carrierName?: string;
  trackingNumber?: string;
  notes?: string;
  createdAt: string;
  updatedAt: string;
  invoiceId?: string;
}

export interface MarketplaceCartItem {
  part: AutoPart;
  quantity: number;
}

export interface PartnerBrand {
  id: string;
  name: string;
  logoUrl?: string;
  taglineFr?: string;
  taglineAr?: string;
  taglineEn?: string;
  descriptionFr?: string;
  descriptionAr?: string;
  descriptionEn?: string;
  originCountry: string;
  specialtyFr: string;
  specialtyAr: string;
  specialtyEn: string;
  phone?: string;
  whatsapp?: string;
  website?: string;
  catalogUrl?: string;
  isOfficialPartner: boolean;
  partnerTier: 'platinum' | 'gold' | 'silver';
  featuredProductsCount?: number;
  rating?: number;
}

export type MechanicSpecialty =
  | 'mecanique_generale'
  | 'electricite_scanner'
  | 'climatisation'
  | 'boite_automatique'
  | 'freinage_suspension'
  | 'injection_diesel'
  | 'tolerie_peinture'
  | 'vidange_express';

export interface Mechanic {
  id: string;
  storeId?: string;
  workshopName: string;
  ownerName: string;
  phone: string;
  phoneSecondary?: string;
  whatsapp?: string;
  wilayaCode: string;
  wilayaName: string;
  commune: string;
  address: string;
  specialties: MechanicSpecialty[];
  supportedBrands?: string[];
  rating: number;
  reviewCount: number;
  isVerifiedPartner: boolean;
  isOpenNow: boolean;
  workingHours?: string;
  latitude?: number;
  longitude?: number;
  avatarUrl?: string;
  description?: string;
  servicesOffered?: {
    id: string;
    titleFr: string;
    titleAr: string;
    titleEn?: string;
    estimatedPrice?: number;
  }[];
  createdAt: string;
}

export type JobCardStatus =
  | 'recu'
  | 'diagnostic'
  | 'attente_pieces'
  | 'en_cours'
  | 'pret'
  | 'livre'
  | 'annule';

export interface WorkshopPartItem {
  partId?: string;
  partName: string;
  referenceOEM?: string;
  quantity: number;
  unitPrice: number;
  totalPrice: number;
  source: 'magasin' | 'externe' | 'client';
}

export interface WorkshopJobCard {
  id: string;
  jobNumber: string; // e.g. "REP-2026-0042"
  storeId?: string;
  customerName: string;
  customerPhone: string;
  customerAddress?: string;
  vehicleMake: string; // e.g. "Renault"
  vehicleModel: string; // e.g. "Symbol 1.2"
  vehicleYear?: number;
  plateNumber: string; // e.g. "01234-116-16"
  mileageKm?: number;
  chassisVin?: string;
  reportedIssue: string;
  diagnosticNotes?: string;
  assignedMechanicId?: string;
  assignedMechanicName?: string;
  parts: WorkshopPartItem[];
  partsTotal: number;
  laborCost: number;
  discount: number;
  totalAmount: number;
  paidAmount: number;
  dueAmount: number;
  status: JobCardStatus;
  receivedDate: string;
  estimatedDeliveryDate?: string;
  completedDate?: string;
  warrantyDays?: number;
  createdByUserId?: string;
  notes?: string;
}



