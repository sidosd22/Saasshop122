import {
  AlertTriangle,
  Barcode,
  Boxes,
  Camera,
  CheckCircle2,
  Download,
  Edit2,
  FileSpreadsheet,
  Filter,
  Globe,
  Layers,
  Loader2,
  Minus,
  Plus,
  Search,
  Share2,
  Tag,
  Trash2
} from 'lucide-react';
import React, { useMemo, useState } from 'react';
import { AutoPart, Brand, Category, StoreSettings } from '../../types';
import { CameraBarcodeScannerModal } from '../Common/CameraBarcodeScannerModal';
import { formatDA, formatNumber } from '../../lib/format';
import { useLanguage } from '../../context/LanguageContext';

interface ProductListProps {
  parts: AutoPart[];
  categories: Category[];
  brands: Brand[];
  settings: StoreSettings;
  searchQuery: string;
  setSearchQuery: (q: string) => void;
  onOpenAddModal: () => void;
  onOpenEditModal: (part: AutoPart) => void;
  onDeletePart: (partId: string) => void;
  onUpdateStockQty: (partId: string, newQty: number) => void;
  onPrintBarcode: (part: AutoPart) => void;
  onToggleMarketplacePublish?: (part: AutoPart) => Promise<void> | void;
  publishingPartId?: string | null;
}

export const ProductList: React.FC<ProductListProps> = ({
  parts,
  categories,
  brands,
  settings,
  searchQuery,
  setSearchQuery,
  onOpenAddModal,
  onOpenEditModal,
  onDeletePart,
  onUpdateStockQty,
  onPrintBarcode,
  onToggleMarketplacePublish,
  publishingPartId,
}) => {
  const { t } = useLanguage();
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [selectedBrand, setSelectedBrand] = useState<string>('all');
  const [stockFilter, setStockFilter] = useState<'all' | 'low' | 'available'>('all');
  const [isCameraOpen, setIsCameraOpen] = useState<boolean>(false);

  // Filtered Parts
  const filteredParts = useMemo(() => {
    return parts.filter((part) => {
      // Search term match
      const q = searchQuery.toLowerCase().trim();
      const matchesSearch =
        !q ||
        part.name.toLowerCase().includes(q) ||
        part.referenceOEM.toLowerCase().includes(q) ||
        part.barcode.toLowerCase().includes(q) ||
        part.compatibleModels.some((m) => m.toLowerCase().includes(q)) ||
        (part.locationShelf && part.locationShelf.toLowerCase().includes(q));

      // Category match
      const matchesCat = selectedCategory === 'all' || part.categoryId === selectedCategory;

      // Brand match
      const matchesBrand = selectedBrand === 'all' || part.brandId === selectedBrand;

      // Stock status match
      const isLow = part.stockQuantity <= part.minStockAlert;
      const matchesStock =
        stockFilter === 'all' ||
        (stockFilter === 'low' && isLow) ||
        (stockFilter === 'available' && part.stockQuantity > 0);

      return matchesSearch && matchesCat && matchesBrand && matchesStock;
    });
  }, [parts, searchQuery, selectedCategory, selectedBrand, stockFilter]);

  // Lookup helper maps
  const categoryMap = useMemo(() => new Map(categories.map((c) => [c.id, c.name])), [categories]);
  const brandMap = useMemo(() => new Map(brands.map((b) => [b.id, b.name])), [brands]);

  // Export inventory to CSV / Excel
  const handleExportCSV = () => {
    const partsToExport = filteredParts.length > 0 ? filteredParts : parts;
    if (partsToExport.length === 0) {
      alert(t('stock.noPartsFound'));
      return;
    }

    const headers = [
      "Nom de la pièce",
      "Référence OEM",
      "Code-Barres",
      "Catégorie",
      "Marque",
      "Quantité en Stock",
      "Stock Min (Alerte)",
      "Prix d'Achat (DA)",
      "Prix Vente Détail (DA)",
      "Prix Vente Gros (DA)",
      "Valeur Stock Achat (DA)",
      "Valeur Stock Vente (DA)",
      "Emplacement Rayon",
      "Modèles Compatibles",
      "Statut Marché Régional"
    ];

    const rows = partsToExport.map((part) => {
      const catName = categoryMap.get(part.categoryId) || part.categoryName || 'N/A';
      const brandName = brandMap.get(part.brandId) || part.brandName || 'N/A';
      const purchasePrice = part.purchasePrice || 0;
      const retailPrice = part.sellingPriceRetail || part.sellingPrice || 0;
      const wholesalePrice = part.sellingPriceWholesale || 0;
      const qty = part.stockQuantity || 0;
      const purchaseVal = qty * purchasePrice;
      const retailVal = qty * retailPrice;
      const models = (part.compatibleModels || []).join('; ');
      const published = part.isPublishedToMarketplace ? 'Publié' : 'Non publié';

      return [
        `"${(part.name || '').replace(/"/g, '""')}"`,
        `"${(part.referenceOEM || '').replace(/"/g, '""')}"`,
        `"${(part.barcode || '').replace(/"/g, '""')}"`,
        `"${catName.replace(/"/g, '""')}"`,
        `"${brandName.replace(/"/g, '""')}"`,
        qty,
        part.minStockAlert || 0,
        purchasePrice,
        retailPrice,
        wholesalePrice,
        purchaseVal,
        retailVal,
        `"${(part.locationShelf || '').replace(/"/g, '""')}"`,
        `"${models.replace(/"/g, '""')}"`,
        `"${published}"`
      ].join(';');
    });

    const csvContent = '\uFEFF' + [headers.join(';'), ...rows].join('\r\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    const today = new Date().toISOString().split('T')[0];
    link.setAttribute('href', url);
    link.setAttribute('download', `Inventaire_Stock_${today}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5 animate-fade-in pb-12">
      
      {/* Header Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-[#1e293b] p-6 rounded-xl border border-[#334155]">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            {t('stock.title')}
            <span className="text-[10px] font-extrabold px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20">
              <span dir="ltr" className="font-mono">{filteredParts.length}</span> {t('stock.referencesCount')}
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            {t('stock.subtitle')}
          </p>
        </div>

        <div className="flex items-center gap-3 self-start md:self-auto flex-wrap">
          <button
            onClick={handleExportCSV}
            title={t('stock.exportCsvTitle')}
            className="flex items-center gap-2 px-3.5 py-2.5 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 font-bold text-xs rounded-lg border border-emerald-500/40 transition-all active:scale-95 shadow-sm cursor-pointer"
          >
            <FileSpreadsheet className="w-4 h-4 text-emerald-400" />
            <span>{t('stock.exportCsv')}</span>
          </button>

          <button
            onClick={onOpenAddModal}
            className="flex items-center gap-2 px-4 py-2.5 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg shadow-md transition-all active:scale-95 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>{t('stock.newPartBtn')}</span>
          </button>
        </div>
      </div>

      {/* Filters Toolbar */}
      <div className="bg-[#1e293b] p-4 rounded-xl border border-[#334155] grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        
        {/* Search Input */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={t('stock.filterSearchPlaceholder')}
            className="w-full pl-9 pr-3 py-2 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-lg text-slate-100 placeholder-slate-400 focus:outline-none"
          />
        </div>

        {/* Category Select */}
        <select
          value={selectedCategory}
          onChange={(e) => setSelectedCategory(e.target.value)}
          className="px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-lg text-slate-100 focus:outline-none cursor-pointer"
        >
          <option value="all">{t('stock.allCategoriesOption')}</option>
          {categories.map((cat) => (
            <option key={cat.id} value={cat.id}>
              {cat.name}
            </option>
          ))}
        </select>

        {/* Brand Select */}
        <select
          value={selectedBrand}
          onChange={(e) => setSelectedBrand(e.target.value)}
          className="px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-lg text-slate-100 focus:outline-none cursor-pointer"
        >
          <option value="all">{t('stock.allBrandsOption')}</option>
          {brands.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
            </option>
          ))}
        </select>

        {/* Stock Filter Select */}
        <select
          value={stockFilter}
          onChange={(e) => setStockFilter(e.target.value as any)}
          className="px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-lg text-slate-100 focus:outline-none font-medium cursor-pointer"
        >
          <option value="all">{t('stock.allStockLevels')}</option>
          <option value="low">{t('stock.lowStockOnly')}</option>
          <option value="available">{t('stock.availableOnly')}</option>
        </select>

      </div>

      {/* Parts Data Table */}
      <div className="bg-[#1e293b] rounded-xl border border-[#334155] overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#0f172a] text-slate-400 font-bold border-b border-[#334155] uppercase tracking-wider text-[11px]">
                <th className="p-3.5">{t('stock.thDesignation')}</th>
                <th className="p-3.5">{t('stock.thCategoryBrand')}</th>
                <th className="p-3.5">{t('stock.thCompatibility')}</th>
                <th className="p-3.5 text-center">{t('stock.thStockShelf')}</th>
                <th className="p-3.5 text-right">{t('stock.thPurchasePrice')}</th>
                <th className="p-3.5 text-right">{t('stock.thRetailPrice')}</th>
                <th className="p-3.5 text-center">{t('stock.thMarketplace')}</th>
                <th className="p-3.5 text-center">{t('stock.thActions')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#334155] text-slate-200">
              {filteredParts.length === 0 ? (
                <tr>
                  <td colSpan={8} className="text-center p-8 text-slate-400">
                    {t('stock.noPartsFound')}
                  </td>
                </tr>
              ) : (
                filteredParts.map((part) => {
                  const isLow = part.stockQuantity <= part.minStockAlert;

                  return (
                    <tr
                      key={part.id}
                      className="hover:bg-[#334155]/40 transition-colors"
                    >
                      {/* Name & OEM */}
                      <td className="p-3.5">
                        <div className="font-bold text-slate-100">
                          {part.name}
                        </div>
                        <div className="flex items-center gap-2 mt-0.5">
                          <span className="font-mono text-[11px] text-blue-400 font-semibold bg-blue-500/10 px-1.5 py-0.2 rounded border border-blue-500/20" dir="ltr">
                            OEM: {part.referenceOEM}
                          </span>
                          <span className="text-[10px] text-slate-400" dir="ltr">
                            CB: {part.barcode}
                          </span>
                        </div>
                      </td>

                      {/* Category & Brand */}
                      <td className="p-3.5">
                        <div className="font-medium text-slate-200">
                          {categoryMap.get(part.categoryId) || 'Non classé'}
                        </div>
                        <div className="text-[11px] font-semibold text-slate-400">
                          {brandMap.get(part.brandId) || 'Autre'}
                        </div>
                      </td>

                      {/* Compatible Models */}
                      <td className="p-3.5 max-w-xs">
                        <div className="flex flex-wrap gap-1">
                          {part.compatibleModels?.map((mod, idx) => (
                            <span
                              key={idx}
                              className="text-[10px] px-1.5 py-0.5 rounded bg-[#0f172a] text-slate-300 font-medium border border-[#334155]"
                            >
                              {mod}
                            </span>
                          ))}
                        </div>
                      </td>

                      {/* Stock Quantity & Quick Adjustment */}
                      <td className="p-3.5 text-center">
                        <div className="flex items-center justify-center gap-1.5">
                          <button
                            onClick={() => onUpdateStockQty(part.id, Math.max(0, part.stockQuantity - 1))}
                            className="p-1 hover:bg-[#334155] rounded text-slate-300 transition-colors cursor-pointer"
                            title="Diminuer stock (-1)"
                          >
                            <Minus className="w-3 h-3" />
                          </button>

                          <span
                            className={`px-2.5 py-0.5 rounded font-extrabold text-xs min-w-[2.5rem] text-center ${
                              isLow
                                ? 'bg-red-500/15 text-red-400 border border-red-500/30'
                                : 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'
                            }`}
                          >
                            <span dir="ltr" className="inline-block font-mono">{part.stockQuantity}</span> {part.unit || t('stock.unit')}
                          </span>

                          <button
                            onClick={() => onUpdateStockQty(part.id, part.stockQuantity + 1)}
                            className="p-1 hover:bg-[#334155] rounded text-slate-300 transition-colors cursor-pointer"
                            title="Augmenter stock (+1)"
                          >
                            <Plus className="w-3 h-3" />
                          </button>
                        </div>

                        <div className="text-[10px] text-slate-400 mt-1">
                          <span dir="ltr">{part.locationShelf || t('stock.noShelf')}</span> (<span dir="ltr" className="font-mono">Min: {part.minStockAlert}</span>)
                        </div>
                      </td>

                      {/* Purchase Price */}
                      <td className="p-3.5 text-right font-medium text-slate-400">
                        <span dir="ltr" className="inline-block font-mono">
                          {formatDA(part.purchasePrice, settings.currencySymbol)}
                        </span>
                      </td>

                      {/* Selling Price Retail */}
                      <td className="p-3.5 text-right">
                        <div className="font-extrabold text-slate-100 text-xs">
                          <span dir="ltr" className="inline-block font-mono">
                            {formatDA(part.sellingPriceRetail || part.sellingPrice, settings.currencySymbol)}
                          </span>
                        </div>
                        <div className="text-[10px] text-slate-400">
                          {t('stock.wholesaleShort')}{' '}
                          <span dir="ltr" className="inline-block font-mono">
                            {formatDA(part.sellingPriceWholesale || part.sellingPriceRetail, settings.currencySymbol)}
                          </span>
                        </div>
                      </td>

                      {/* Marketplace Toggle */}
                      <td className="p-3.5 text-center">
                        <button
                          type="button"
                          disabled={publishingPartId === part.id}
                          onClick={() => onToggleMarketplacePublish?.(part)}
                          className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold transition-all border cursor-pointer ${
                            publishingPartId === part.id
                              ? 'bg-blue-500/20 text-blue-400 border-blue-500/40 cursor-wait opacity-80'
                              : part.isPublishedToMarketplace
                              ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40 hover:bg-emerald-500/30'
                              : 'bg-slate-800 text-slate-400 border-slate-700 hover:bg-slate-700 hover:text-slate-200'
                          }`}
                          title={
                            publishingPartId === part.id
                              ? t('stock.syncing')
                              : part.isPublishedToMarketplace
                              ? t('stock.published')
                              : t('stock.publish')
                          }
                        >
                          {publishingPartId === part.id ? (
                            <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-400" />
                          ) : (
                            <Globe className={`w-3.5 h-3.5 ${part.isPublishedToMarketplace ? 'text-emerald-400 animate-pulse' : 'text-slate-400'}`} />
                          )}
                          <span>
                            {publishingPartId === part.id
                              ? t('stock.syncing')
                              : part.isPublishedToMarketplace
                              ? t('stock.published')
                              : t('stock.publish')}
                          </span>
                        </button>
                      </td>

                      {/* Row Actions */}
                      <td className="p-3.5 text-center">
                        <div className="flex items-center justify-center gap-1">
                          <button
                            onClick={() => onPrintBarcode(part)}
                            className="p-1.5 hover:bg-blue-500/20 text-blue-400 rounded transition-colors cursor-pointer"
                            title={t('stock.printBarcodeTooltip')}
                          >
                            <Barcode className="w-4 h-4" />
                          </button>

                          <button
                            onClick={() => onOpenEditModal(part)}
                            className="p-1.5 hover:bg-slate-700 text-slate-300 rounded transition-colors cursor-pointer"
                            title={t('stock.editTooltip')}
                          >
                            <Edit2 className="w-4 h-4" />
                          </button>

                          <button
                            onClick={() => {
                              if (confirm(`${t('stock.deleteConfirm')} "${part.name}" ?`)) {
                                onDeletePart(part.id);
                              }
                            }}
                            className="p-1.5 hover:bg-red-500/20 text-red-400 rounded transition-colors cursor-pointer"
                            title={t('stock.deleteTooltip')}
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>

                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
};
