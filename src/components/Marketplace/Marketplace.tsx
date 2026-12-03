import React, { useState, useMemo, useEffect } from 'react';
import {
  Globe,
  Search,
  Filter,
  Phone,
  MessageCircle,
  Building2,
  MapPin,
  Tag,
  CheckCircle2,
  Store,
  ExternalLink,
  Zap,
  ShoppingBag,
  Award,
  Sparkles,
  Camera,
  ShoppingCart,
  Package,
  Plus,
  ArrowRight,
  ShieldCheck,
  Eye,
  EyeOff,
  Layers,
} from 'lucide-react';
import { AutoPart, Brand, Category, NORTH_AFRICAN_HUBS, StoreSettings, MarketplaceCartItem } from '../../types';
import { formatDA } from '../../lib/format';
import { useLanguage } from '../../context/LanguageContext';
import { ImageSearchModal } from './ImageSearchModal';
import { MarketplaceCartModal } from './MarketplaceCartModal';
import { MarketplaceOrdersModal } from './MarketplaceOrdersModal';
import { PartnerBrandsShowcase } from './PartnerBrandsShowcase';

interface MarketplaceProps {
  parts: AutoPart[];
  categories: Category[];
  brands: Brand[];
  settings: StoreSettings;
  onTogglePublish?: (part: AutoPart) => void;
  userStoreId?: string;
  isSuperAdmin?: boolean;
}

export type MarketViewMode = 'all' | 'retail' | 'wholesale';

export const Marketplace: React.FC<MarketplaceProps> = ({
  parts,
  categories,
  brands,
  settings,
  onTogglePublish,
  userStoreId,
  isSuperAdmin = false,
}) => {
  const { language, t, isRTL } = useLanguage();

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCountry, setSelectedCountry] = useState<string>('all');
  const [selectedHub, setSelectedHub] = useState<string>('all');
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [viewMode, setViewMode] = useState<MarketViewMode>('all');
  const [showPartnersShowcase, setShowPartnersShowcase] = useState(true);

  // Modals state
  const [isImageSearchOpen, setIsImageSearchOpen] = useState(false);
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [isOrdersOpen, setIsOrdersOpen] = useState(false);

  // Shopping Cart state with LocalStorage persistence
  const [cartItems, setCartItems] = useState<MarketplaceCartItem[]>(() => {
    try {
      const saved = localStorage.getItem(`autoparts_cart_${userStoreId || 'guest'}`);
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(`autoparts_cart_${userStoreId || 'guest'}`, JSON.stringify(cartItems));
    } catch (e) {
      console.warn('Failed to save cart to localStorage:', e);
    }
  }, [cartItems, userStoreId]);

  const totalCartCount = cartItems.reduce((acc, ci) => acc + ci.quantity, 0);

  const handleAddToCart = (part: AutoPart) => {
    setCartItems((prev) => {
      const existing = prev.find((item) => item.part.id === part.id);
      if (existing) {
        return prev.map((item) =>
          item.part.id === part.id ? { ...item, quantity: item.quantity + 1 } : item
        );
      }
      return [...prev, { part, quantity: 1 }];
    });
  };

  const handleUpdateCartQty = (partId: string, delta: number) => {
    setCartItems((prev) =>
      prev
        .map((item) => {
          if (item.part.id === partId) {
            const newQty = item.quantity + delta;
            return newQty > 0 ? { ...item, quantity: newQty } : null;
          }
          return item;
        })
        .filter(Boolean) as MarketplaceCartItem[]
    );
  };

  const handleRemoveFromCart = (partId: string) => {
    setCartItems((prev) => prev.filter((item) => item.part.id !== partId));
  };

  const handleClearCart = () => {
    setCartItems([]);
  };

  // Helper to check if store has Grossiste/Importateur plan or identity
  const isImporterOrWholesaleStore = (part: AutoPart): boolean => {
    const plan = (part.storePlan || '').toLowerCase();
    const name = (part.storeName || '').toLowerCase();
    return (
      plan.includes('grossiste') ||
      plan.includes('importateur') ||
      plan.includes('wholesale') ||
      plan.includes('importer') ||
      name.includes('grossiste') ||
      name.includes('import') ||
      name.includes('wholesale') ||
      name.includes('توزيع') ||
      name.includes('استيراد') ||
      name.includes('جملة')
    );
  };

  // Filter available Hubs based on selected Country
  const availableHubs = useMemo(() => {
    if (selectedCountry === 'all') {
      return NORTH_AFRICAN_HUBS.flatMap((c) =>
        c.hubs.map((h) => ({
          ...h,
          countryCode: c.countryCode,
          countryName: language === 'ar' ? c.countryNameAr : c.countryNameFr,
        }))
      );
    }
    const countryData = NORTH_AFRICAN_HUBS.find((c) => c.countryCode === selectedCountry);
    if (!countryData) return [];
    return countryData.hubs.map((h) => ({
      ...h,
      countryCode: countryData.countryCode,
      countryName: language === 'ar' ? countryData.countryNameAr : countryData.countryNameFr,
    }));
  }, [selectedCountry, language]);

  // When country changes, reset hub if invalid
  useEffect(() => {
    if (selectedHub !== 'all') {
      const isValid = availableHubs.some((h) => h.id === selectedHub);
      if (!isValid) setSelectedHub('all');
    }
  }, [selectedCountry, availableHubs, selectedHub]);

  // 1. Publishing & Public Visibility Rules:
  // Public users: see ONLY (isPublishedToMarketplace === true AND stockQuantity > 0)
  // Store Owner: sees their own store products (even unpublished or 0 stock)
  const publishedParts = useMemo(() => {
    return parts.filter((p) => {
      const isOwner = Boolean(userStoreId && p.storeId === userStoreId);
      if (isOwner) return true; // Owner can view and toggle publish
      return Boolean(p.isPublishedToMarketplace && p.stockQuantity > 0);
    });
  }, [parts, userStoreId]);

  // 2. Filtered and Ranked dataset based on search, country, hub, category, and viewMode
  const filteredList = useMemo(() => {
    const list = publishedParts.filter((part) => {
      const q = searchQuery.toLowerCase().trim();
      const matchesQuery =
        !q ||
        part.name.toLowerCase().includes(q) ||
        part.referenceOEM.toLowerCase().includes(q) ||
        part.barcode.toLowerCase().includes(q) ||
        (part.categoryName && part.categoryName.toLowerCase().includes(q)) ||
        (part.brandName && part.brandName.toLowerCase().includes(q)) ||
        (part.compatibleModels && part.compatibleModels.some((m) => m.toLowerCase().includes(q))) ||
        (part.storeName && part.storeName.toLowerCase().includes(q));

      const matchesCat = selectedCategory === 'all' || part.categoryId === selectedCategory;
      const matchesHub = selectedHub === 'all' || part.regionalHubId === selectedHub;

      // Country filtering
      let matchesCountry = true;
      if (selectedCountry !== 'all') {
        const countryHubIds = availableHubs.map((h) => h.id);
        matchesCountry = !part.regionalHubId || countryHubIds.includes(part.regionalHubId);
      }

      // Retail vs Wholesale separation
      const isWholesaleItem = isImporterOrWholesaleStore(part);
      let matchesViewMode = true;
      if (viewMode === 'retail') {
        // Only retail products (hide pure wholesaler/importer stores)
        matchesViewMode = !isWholesaleItem;
      } else if (viewMode === 'wholesale') {
        // Only wholesale / importer products
        matchesViewMode = isWholesaleItem;
      }

      return matchesQuery && matchesCat && matchesHub && matchesCountry && matchesViewMode;
    });

    // Top Ranking: In Wholesale or All view, prioritize Importer/Wholesaler plan stores first
    return [...list].sort((a, b) => {
      const aTop = isImporterOrWholesaleStore(a);
      const bTop = isImporterOrWholesaleStore(b);
      if (aTop && !bTop) return -1;
      if (!aTop && bTop) return 1;
      return 0;
    });
  }, [publishedParts, searchQuery, selectedCategory, selectedHub, selectedCountry, availableHubs, viewMode]);

  const handleApplyAISearch = (queryText: string, oem?: string) => {
    setSearchQuery(oem || queryText);
  };

  return (
    <div className="space-y-6 animate-fade-in pb-16">
      
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-blue-950 to-slate-900 p-6 md:p-8 rounded-2xl border border-blue-500/30 shadow-xl relative overflow-hidden">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/20 text-blue-300 text-xs font-bold border border-blue-500/30">
              <Globe className="w-4 h-4 text-blue-400" />
              <span>{t('marketplace.subtitle')}</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">
              {t('marketplace.title')}
            </h1>
            <p className="text-xs md:text-sm text-slate-300 max-w-2xl leading-relaxed">
              {t('marketplace.tagline')}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* Orders Management Button */}
            <button
              type="button"
              onClick={() => setIsOrdersOpen(true)}
              className="px-4 py-3 bg-slate-900/90 hover:bg-slate-800 text-white font-bold text-xs rounded-xl border border-blue-500/40 shadow-lg flex items-center gap-2 transition-all cursor-pointer"
            >
              <Package className="w-4 h-4 text-cyan-400" />
              <span>{t('marketplace.myOrders')}</span>
            </button>

            {/* Header Cart Button */}
            <button
              type="button"
              onClick={() => setIsCartOpen(true)}
              className="relative px-4 py-3 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-extrabold text-xs rounded-xl shadow-xl flex items-center gap-2.5 transition-all cursor-pointer"
            >
              <ShoppingCart className="w-4 h-4" />
              <span>{t('marketplace.cart')}</span>
              {totalCartCount > 0 && (
                <span className="bg-amber-400 text-slate-950 font-black text-[10px] px-2 py-0.5 rounded-full shadow">
                  {totalCartCount}
                </span>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Feature: Official Partner Brands Showcase */}
      {showPartnersShowcase && (
        <PartnerBrandsShowcase onSelectBrand={(brandName) => setSearchQuery(brandName)} />
      )}

      {/* Search, Country, Retail/Wholesale Filters Toolbar */}
      <div className="bg-[#1e293b] p-4 md:p-5 rounded-2xl border border-[#334155] space-y-4 shadow-sm">
        
        {/* Row 1: Retail vs Wholesale Mode Selector Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-700/60 pb-3.5">
          <div className="flex items-center gap-1.5 bg-[#0f172a] p-1 rounded-xl border border-[#334155]">
            <button
              type="button"
              onClick={() => setViewMode('all')}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
                viewMode === 'all'
                  ? 'bg-blue-600 text-white shadow'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {t('marketplace.tabAll')}
            </button>

            <button
              type="button"
              onClick={() => setViewMode('retail')}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all ${
                viewMode === 'retail'
                  ? 'bg-emerald-600 text-white shadow'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {t('marketplace.tabRetail')}
            </button>

            <button
              type="button"
              onClick={() => setViewMode('wholesale')}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 ${
                viewMode === 'wholesale'
                  ? 'bg-amber-500 text-slate-950 font-black shadow'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Award className="w-3.5 h-3.5" />
              <span>{t('marketplace.tabWholesale')}</span>
            </button>
          </div>

          <div className="flex items-center gap-2 text-xs text-slate-400">
            <span>
              {language === 'ar' ? 'عرض النتائج :' : 'Affichage :'} <strong className="text-white font-mono">{filteredList.length}</strong>
            </span>
          </div>
        </div>

        {/* Row 2: Search Inputs & Multi-Country & Hub Filters */}
        <div className="grid grid-cols-1 sm:grid-cols-12 gap-3">
          
          {/* Main Search Input */}
          <div className="sm:col-span-4 relative">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={t('marketplace.searchPlaceholder')}
              className="w-full pl-10 pr-4 py-2.5 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-xl text-slate-100 placeholder-slate-400 focus:outline-none"
            />
          </div>

          {/* AI Image Scan Button */}
          <div className="sm:col-span-2">
            <button
              type="button"
              onClick={() => setIsImageSearchOpen(true)}
              className="w-full h-full py-2.5 px-3 bg-gradient-to-r from-blue-600 via-indigo-600 to-blue-700 hover:from-blue-500 hover:to-indigo-500 text-white font-extrabold text-xs rounded-xl shadow-md border border-blue-400/40 flex items-center justify-center gap-2 transition-all transform active:scale-98 cursor-pointer"
              title={t('marketplace.aiScanTitle')}
            >
              <Sparkles className="w-3.5 h-3.5 text-amber-300 animate-pulse" />
              <span>{t('marketplace.aiScanBtn')}</span>
            </button>
          </div>

          {/* Country Separation Filter (DZ, MA, TN, LY, EG) */}
          <div className="sm:col-span-2 relative">
            <select
              value={selectedCountry}
              onChange={(e) => setSelectedCountry(e.target.value)}
              className="w-full px-3 py-2.5 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-xl text-slate-100 focus:outline-none font-bold cursor-pointer"
            >
              <option value="all">🌍 {t('marketplace.allCountries')}</option>
              {NORTH_AFRICAN_HUBS.map((c) => (
                <option key={c.countryCode} value={c.countryCode}>
                  {c.countryCode === 'DZD' ? '🇩🇿 Algérie (الجزائر)' :
                   c.countryCode === 'MAD' ? '🇲🇦 Maroc (المغرب)' :
                   c.countryCode === 'TND' ? '🇹🇳 Tunisie (تونس)' :
                   c.countryCode === 'LYD' ? '🇱🇾 Libye (ليبيا)' :
                   c.countryCode === 'EGP' ? '🇪🇬 Égypte (مصر)' : c.countryNameFr}
                </option>
              ))}
            </select>
          </div>

          {/* Regional Market Hub Selector */}
          <div className="sm:col-span-2 relative">
            <select
              value={selectedHub}
              onChange={(e) => setSelectedHub(e.target.value)}
              className="w-full px-3 py-2.5 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-xl text-slate-100 focus:outline-none font-medium cursor-pointer"
            >
              <option value="all">📍 {t('marketplace.allHubs')}</option>
              {availableHubs.map((hub) => (
                <option key={hub.id} value={hub.id}>
                  {language === 'ar' ? hub.nameAr : hub.nameFr}
                </option>
              ))}
            </select>
          </div>

          {/* Category Selector */}
          <div className="sm:col-span-2 relative">
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="w-full px-3 py-2.5 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-xl text-slate-100 focus:outline-none cursor-pointer"
            >
              <option value="all">{t('marketplace.allCategories')}</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>

        </div>

        {searchQuery && (
          <div className="flex items-center justify-between pt-1 text-xs text-slate-400">
            <span>
              {t('marketplace.activeFilter')} <strong className="text-blue-400 font-mono">"{searchQuery}"</strong> ({filteredList.length} résultats)
            </span>
            <button
              type="button"
              onClick={() => setSearchQuery('')}
              className="text-[11px] text-red-400 hover:underline cursor-pointer"
            >
              {t('marketplace.clearFilter')}
            </button>
          </div>
        )}
      </div>

      {/* Grid of Parts in Marketplace */}
      {filteredList.length === 0 ? (
        <div className="bg-[#1e293b] rounded-2xl border border-[#334155] p-12 text-center space-y-4">
          <ShoppingBag className="w-12 h-12 text-slate-500 mx-auto" />
          <h3 className="text-base font-bold text-slate-200">{t('marketplace.noPartsFound')}</h3>
          <p className="text-xs text-slate-400 max-w-md mx-auto">
            {t('marketplace.noPartsFoundHint')}
          </p>
          <button
            type="button"
            onClick={() => setIsImageSearchOpen(true)}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-xl inline-flex items-center gap-2 transition-all cursor-pointer shadow"
          >
            <Sparkles className="w-3.5 h-3.5 text-amber-300" />
            <span>{t('marketplace.launchAiSearch')}</span>
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredList.map((part) => {
            const isOwner = Boolean(userStoreId && part.storeId === userStoreId);
            const isImporter = isImporterOrWholesaleStore(part);
            const retailPrice =
              part.sellingPriceRetail ||
              part.sellingPrice ||
              part.sellingPriceWholesale ||
              part.purchasePrice ||
              0;
            const wholesalePrice = part.sellingPriceWholesale || retailPrice;
            const cleanPhone = (part.storePhone || settings.phone || '+213550000000').replace(/[^0-9]/g, '');

            const whatsappMessage = encodeURIComponent(
              language === 'ar'
                ? `السلام عليكم، أنا مهتم بهذه القطعة عبر سوق Garage Manager DZ :\n- القطعة : ${part.name}\n- المرجع OEM : ${part.referenceOEM}\n- الماركة : ${part.brandName || 'Origine'}\n- السعر : ${formatDA(retailPrice, settings.currencySymbol)}\nهل هي متوفرة حالياً في المخزن ؟`
                : `Bonjour, je suis intéressé par votre pièce sur le Marché Garage Manager DZ :\n- Pièce : ${part.name}\n- Réf OEM : ${part.referenceOEM}\n- Marque : ${part.brandName || 'Origine'}\n- Prix affiché : ${formatDA(retailPrice, settings.currencySymbol)}\nEst-elle disponible en stock ?`
            );

            return (
              <div
                key={part.id}
                className={`bg-[#1e293b] rounded-2xl border p-5 space-y-4 flex flex-col justify-between transition-all group hover:shadow-xl ${
                  isImporter
                    ? 'border-amber-500/40 hover:border-amber-400 shadow-amber-500/5'
                    : 'border-[#334155] hover:border-blue-500/50'
                }`}
              >
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className="font-mono text-xs text-blue-400 font-bold bg-blue-500/10 px-2 py-0.5 rounded border border-blue-500/20">
                        OEM: {part.referenceOEM}
                      </span>
                      {isImporter && (
                        <span className="inline-flex items-center gap-1 text-[10px] bg-gradient-to-r from-amber-500/20 to-yellow-500/20 text-amber-300 font-extrabold px-2 py-0.5 rounded border border-amber-500/50 shadow-sm">
                          <Award className="w-3 h-3 text-amber-400" />
                          <span>{t('marketplace.importerBadge')}</span>
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-1.5">
                      <span className="text-[10px] bg-slate-800 text-slate-300 font-semibold px-2 py-0.5 rounded border border-slate-700">
                        {part.brandName || 'Marque Origine'}
                      </span>
                      {isOwner && (
                        <span className={`text-[9px] px-2 py-0.5 rounded font-black border ${
                          part.isPublishedToMarketplace
                            ? 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40'
                            : 'bg-slate-800 text-slate-400 border-slate-700'
                        }`}>
                          {part.isPublishedToMarketplace ? (language === 'ar' ? 'منشور' : 'Publié') : (language === 'ar' ? 'مخزن محلي' : 'Non publié')}
                        </span>
                      )}
                    </div>
                  </div>

                  <h3 className="font-bold text-slate-100 text-sm leading-snug group-hover:text-blue-400 transition-colors">
                    {part.name}
                  </h3>

                  {part.compatibleModels && part.compatibleModels.length > 0 && (
                    <div className="flex flex-wrap gap-1 pt-0.5">
                      {part.compatibleModels.slice(0, 3).map((mod, i) => (
                        <span
                          key={i}
                          className="text-[9px] bg-[#0f172a] text-slate-300 px-2 py-0.5 rounded border border-[#334155]"
                        >
                          {mod}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                {/* Seller, Hub & Price Box */}
                <div className="pt-3 border-t border-[#334155] space-y-2 text-xs">
                  <div className="flex items-center justify-between text-slate-300">
                    <span className="flex items-center gap-1.5 font-semibold text-slate-200">
                      <Store className="w-3.5 h-3.5 text-blue-400" />
                      <span>{part.storeName || settings.storeName}</span>
                    </span>
                    <span className="text-[10px] text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded font-bold">
                      {part.stockQuantity > 0 ? `${part.stockQuantity} ${t('marketplace.inStock')}` : t('marketplace.onOrder')}
                    </span>
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-slate-400">
                    <span className="flex items-center gap-1">
                      <MapPin className="w-3 h-3 text-cyan-400" />
                      <span>{part.regionalHubName || 'Hub Aïn M\'lila / El Eulma'}</span>
                    </span>
                    <div className="flex items-center gap-1.5">
                      {isImporter && part.sellingPriceWholesale ? (
                        <div className="text-right">
                          <span className="text-[10px] text-amber-400 font-bold block">
                            {language === 'ar' ? 'سعر الجملة:' : 'Prix Gros:'}
                          </span>
                          <span className="font-black text-amber-400 text-sm">
                            {formatDA(wholesalePrice, settings.currencySymbol)}
                          </span>
                        </div>
                      ) : (
                        <span className="font-black text-emerald-400 text-sm">
                          {formatDA(retailPrice, settings.currencySymbol)}
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {/* Order & Contact Actions */}
                <div className="pt-2 flex flex-col gap-2">
                  
                  {/* Add to Cart & Direct Order */}
                  <button
                    type="button"
                    onClick={() => handleAddToCart(part)}
                    className="w-full py-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-extrabold text-xs rounded-xl shadow flex items-center justify-center gap-2 transition-all cursor-pointer"
                  >
                    <ShoppingCart className="w-3.5 h-3.5" />
                    <span>{t('marketplace.addToCart')}</span>
                  </button>

                  <div className="flex items-center gap-2">
                    {/* Call Direct */}
                    <a
                      href={`tel:${part.storePhone || settings.phone || '+213550000000'}`}
                      className="flex-1 flex items-center justify-center gap-1.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold text-xs rounded-xl border border-slate-700 transition-all"
                    >
                      <Phone className="w-3.5 h-3.5 text-cyan-400" />
                      <span>{t('marketplace.callDirect')}</span>
                    </a>

                    {/* WhatsApp Deep Link with pre-filled message */}
                    <a
                      href={`https://wa.me/${cleanPhone}?text=${whatsappMessage}`}
                      target="_blank"
                      rel="noreferrer"
                      className="flex-1 flex items-center justify-center gap-1.5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-xl shadow transition-all"
                      title={t('marketplace.negotiateWhatsApp')}
                    >
                      <MessageCircle className="w-3.5 h-3.5" />
                      <span>{t('marketplace.negotiateWhatsApp')}</span>
                    </a>

                    {/* Owner Publish/Unpublish Toggle */}
                    {isOwner && onTogglePublish && (
                      <button
                        type="button"
                        onClick={() => onTogglePublish(part)}
                        className={`px-3 py-2 rounded-xl text-xs font-black border transition-all cursor-pointer flex items-center gap-1 ${
                          part.isPublishedToMarketplace
                            ? 'bg-slate-800 hover:bg-red-500/20 text-red-400 border-red-500/30'
                            : 'bg-emerald-600 hover:bg-emerald-500 text-white border-emerald-400 shadow'
                        }`}
                        title={part.isPublishedToMarketplace ? t('marketplace.unpublish') : t('marketplace.publish')}
                      >
                        {part.isPublishedToMarketplace ? (
                          <>
                            <EyeOff className="w-3.5 h-3.5" />
                            <span>{t('marketplace.unpublish')}</span>
                          </>
                        ) : (
                          <>
                            <Eye className="w-3.5 h-3.5" />
                            <span>{t('marketplace.publish')}</span>
                          </>
                        )}
                      </button>
                    )}
                  </div>
                </div>

              </div>
            );
          })}
        </div>
      )}

      {/* Feature #1: AI Visual Image Search Modal */}
      <ImageSearchModal
        isOpen={isImageSearchOpen}
        onClose={() => setIsImageSearchOpen(false)}
        onApplySearch={handleApplyAISearch}
      />

      {/* Feature #2: Marketplace Cart & Checkout Drawer */}
      <MarketplaceCartModal
        isOpen={isCartOpen}
        onClose={() => setIsCartOpen(false)}
        cartItems={cartItems}
        onUpdateQty={handleUpdateCartQty}
        onRemoveItem={handleRemoveFromCart}
        onClearCart={handleClearCart}
        settings={settings}
        userStoreId={userStoreId}
        onOrderCreated={() => {
          setIsCartOpen(false);
          setIsOrdersOpen(true);
        }}
      />

      {/* Feature #3: Marketplace Order Management & Tracking Modal */}
      <MarketplaceOrdersModal
        isOpen={isOrdersOpen}
        onClose={() => setIsOrdersOpen(false)}
        userStoreId={userStoreId}
        settings={settings}
        isSuperAdmin={isSuperAdmin}
      />

    </div>
  );
};
