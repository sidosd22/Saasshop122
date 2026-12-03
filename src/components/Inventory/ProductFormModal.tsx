import { Barcode, Plus, RefreshCw, Save, X } from 'lucide-react';
import React, { useEffect, useState } from 'react';
import { generateRandomBarcode } from '../../lib/barcode';
import { AutoPart, Brand, Category } from '../../types';

interface ProductFormModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSave: (partData: Partial<AutoPart>) => void;
  editingPart?: AutoPart | null;
  categories: Category[];
  brands: Brand[];
}

export const ProductFormModal: React.FC<ProductFormModalProps> = ({
  isOpen,
  onClose,
  onSave,
  editingPart,
  categories,
  brands,
}) => {
  const [name, setName] = useState('');
  const [referenceOEM, setReferenceOEM] = useState('');
  const [barcode, setBarcode] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [brandId, setBrandId] = useState('');
  const [compatibleInput, setCompatibleInput] = useState('');
  const [compatibleModels, setCompatibleModels] = useState<string[]>([]);
  const [purchasePrice, setPurchasePrice] = useState<number>(0);
  const [sellingPriceRetail, setSellingPriceRetail] = useState<number>(0);
  const [sellingPriceWholesale, setSellingPriceWholesale] = useState<number>(0);
  const [stockQuantity, setStockQuantity] = useState<number>(10);
  const [minStockAlert, setMinStockAlert] = useState<number>(5);
  const [locationShelf, setLocationShelf] = useState('');
  const [unit, setUnit] = useState('Pièce');
  const [description, setDescription] = useState('');

  useEffect(() => {
    if (editingPart) {
      setName(editingPart.name || '');
      setReferenceOEM(editingPart.referenceOEM || '');
      setBarcode(editingPart.barcode || generateRandomBarcode());
      setCategoryId(editingPart.categoryId || (categories[0]?.id || ''));
      setBrandId(editingPart.brandId || (brands[0]?.id || ''));
      setCompatibleModels(editingPart.compatibleModels || []);
      setPurchasePrice(editingPart.purchasePrice || 0);
      setSellingPriceRetail(editingPart.sellingPriceRetail || 0);
      setSellingPriceWholesale(editingPart.sellingPriceWholesale || 0);
      setStockQuantity(editingPart.stockQuantity ?? 10);
      setMinStockAlert(editingPart.minStockAlert ?? 5);
      setLocationShelf(editingPart.locationShelf || 'Rayon A-01');
      setUnit(editingPart.unit || 'Pièce');
      setDescription(editingPart.description || '');
    } else {
      setName('');
      setReferenceOEM('');
      setBarcode(generateRandomBarcode());
      setCategoryId(categories[0]?.id || '');
      setBrandId(brands[0]?.id || '');
      setCompatibleModels(['Renault Symbol 1.2', 'Dacia Logan']);
      setPurchasePrice(2500);
      setSellingPriceRetail(3800);
      setSellingPriceWholesale(3400);
      setStockQuantity(10);
      setMinStockAlert(5);
      setLocationShelf('Rayon A-01');
      setUnit('Pièce');
      setDescription('');
    }
  }, [editingPart, isOpen, categories, brands]);

  if (!isOpen) return null;

  const handleAddCompatibleModel = () => {
    if (compatibleInput.trim()) {
      setCompatibleModels([...compatibleModels, compatibleInput.trim()]);
      setCompatibleInput('');
    }
  };

  const handleRemoveCompatibleModel = (index: number) => {
    setCompatibleModels(compatibleModels.filter((_, i) => i !== index));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return alert('Veuillez saisir la désignation de la pièce');
    if (!referenceOEM.trim()) return alert('Veuillez saisir la référence OEM');

    onSave({
      id: editingPart?.id,
      name,
      referenceOEM,
      barcode: barcode || generateRandomBarcode(),
      categoryId,
      brandId,
      compatibleModels,
      purchasePrice: Number(purchasePrice),
      sellingPriceRetail: Number(sellingPriceRetail),
      sellingPriceWholesale: Number(sellingPriceWholesale),
      stockQuantity: Number(stockQuantity),
      minStockAlert: Number(minStockAlert),
      locationShelf,
      unit,
      description,
    });

    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/80 backdrop-blur-sm animate-fade-in overflow-y-auto">
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl max-w-2xl w-full my-8 overflow-hidden">
        
        {/* Header */}
        <div className="p-5 bg-gradient-to-r from-slate-900 to-cyan-950 text-white flex items-center justify-between">
          <div>
            <h3 className="font-bold text-base">
              {editingPart ? 'Modifier la Pièce Auto' : 'Ajouter une Nouvelle Pièce Auto'}
            </h3>
            <p className="text-xs text-slate-300">Renseignez les détails techniques, tarifs et références</p>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 hover:bg-white/10 rounded-lg text-slate-300 hover:text-white transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4 max-h-[80vh] overflow-y-auto">
          
          {/* Designation & Reference OEM */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Désignation de la pièce *
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="ex: Plaquettes de frein avant"
                className="w-full px-3 py-2 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none focus:border-cyan-500"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Référence OEM d'Origine *
              </label>
              <input
                type="text"
                required
                value={referenceOEM}
                onChange={(e) => setReferenceOEM(e.target.value)}
                placeholder="ex: 7701208422 ou 5Q0615301F"
                className="w-full px-3 py-2 text-xs font-mono font-bold bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-cyan-600 dark:text-cyan-400 focus:outline-none focus:border-cyan-500"
              />
            </div>
          </div>

          {/* Barcode & Shelf */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Code-barres (EAN13)
              </label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={barcode}
                  onChange={(e) => setBarcode(e.target.value)}
                  className="flex-1 px-3 py-2 text-xs font-mono bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => setBarcode(generateRandomBarcode())}
                  className="px-2.5 py-2 bg-slate-200 dark:bg-slate-700 hover:bg-slate-300 rounded-xl text-slate-700 dark:text-slate-200 transition-colors"
                  title="Générer un code-barres aléatoire"
                >
                  <RefreshCw className="w-4 h-4" />
                </button>
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Emplacement / Rayon Magasin
              </label>
              <input
                type="text"
                value={locationShelf}
                onChange={(e) => setLocationShelf(e.target.value)}
                placeholder="ex: Rayon A-04"
                className="w-full px-3 py-2 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
              />
            </div>
          </div>

          {/* Category & Brand */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Catégorie
              </label>
              <select
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
                className="w-full px-3 py-2 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Marque Équipementier
              </label>
              <select
                value={brandId}
                onChange={(e) => setBrandId(e.target.value)}
                className="w-full px-3 py-2 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
              >
                {brands.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Compatible Car Models */}
          <div>
            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
              Compatibilité Véhicules (Modèles supportés en Algérie)
            </label>
            <div className="flex gap-2 mb-2">
              <input
                type="text"
                value={compatibleInput}
                onChange={(e) => setCompatibleInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    handleAddCompatibleModel();
                  }
                }}
                placeholder="ex: Golf 7 2.0 TDI, Symbol 1.2, Clio 4..."
                className="flex-1 px-3 py-1.5 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
              />
              <button
                type="button"
                onClick={handleAddCompatibleModel}
                className="px-3 py-1.5 bg-cyan-600 text-white font-bold text-xs rounded-xl hover:bg-cyan-500 transition-colors"
              >
                + Ajouter
              </button>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {compatibleModels.map((mod, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs border border-slate-200 dark:border-slate-700"
                >
                  {mod}
                  <button
                    type="button"
                    onClick={() => handleRemoveCompatibleModel(idx)}
                    className="text-slate-400 hover:text-red-500 font-bold"
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
          </div>

          {/* Pricing Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2 border-t border-slate-100 dark:border-slate-800">
            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Prix d'Achat (DA)
              </label>
              <input
                type="number"
                min={0}
                value={purchasePrice}
                onChange={(e) => setPurchasePrice(Number(e.target.value))}
                className="w-full px-3 py-2 text-xs font-bold bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Prix Vente Détail (DA)
              </label>
              <input
                type="number"
                min={0}
                value={sellingPriceRetail}
                onChange={(e) => setSellingPriceRetail(Number(e.target.value))}
                className="w-full px-3 py-2 text-xs font-bold bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-emerald-600 dark:text-emerald-400 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Prix Vente Gros (DA)
              </label>
              <input
                type="number"
                min={0}
                value={sellingPriceWholesale}
                onChange={(e) => setSellingPriceWholesale(Number(e.target.value))}
                className="w-full px-3 py-2 text-xs font-bold bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
              />
            </div>
          </div>

          {/* Stock & Unit Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Quantité en Stock
              </label>
              <input
                type="number"
                min={0}
                value={stockQuantity}
                onChange={(e) => setStockQuantity(Number(e.target.value))}
                className="w-full px-3 py-2 text-xs font-bold bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Seuil d'Alerte Stock Bas
              </label>
              <input
                type="number"
                min={1}
                value={minStockAlert}
                onChange={(e) => setMinStockAlert(Number(e.target.value))}
                className="w-full px-3 py-2 text-xs font-bold bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-amber-600 dark:text-amber-400 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                Unité de Vente
              </label>
              <select
                value={unit}
                onChange={(e) => setUnit(e.target.value)}
                className="w-full px-3 py-2 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
              >
                <option value="Pièce">Pièce</option>
                <option value="Jeu">Jeu</option>
                <option value="Kit">Kit</option>
                <option value="Paire">Paire</option>
                <option value="Bidon">Bidon</option>
                <option value="Litre">Litre</option>
              </select>
            </div>
          </div>

          {/* Description */}
          <div>
            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
              Description / Notes Complémentaires
            </label>
            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Spécifications, origine, garantie..."
              className="w-full px-3 py-2 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
            />
          </div>

          {/* Submit Footer */}
          <div className="pt-4 border-t border-slate-200 dark:border-slate-800 flex items-center justify-end gap-3">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-xs font-bold text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-xl transition-colors"
            >
              Annuler
            </button>

            <button
              type="submit"
              className="flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white font-bold text-xs rounded-xl shadow-lg shadow-cyan-950/30 transition-all"
            >
              <Save className="w-4 h-4" />
              <span>{editingPart ? 'Enregistrer les Modifications' : 'Ajouter au Stock'}</span>
            </button>
          </div>

        </form>

      </div>
    </div>
  );
};
