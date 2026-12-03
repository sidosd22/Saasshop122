import { FolderTree, Plus, Store, Trash2 } from 'lucide-react';
import React, { useState } from 'react';
import { Brand, Category } from '../../types';

interface CategoriesBrandsProps {
  categories: Category[];
  brands: Brand[];
  onAddCategory: (cat: Category) => void;
  onDeleteCategory: (id: string) => void;
  onAddBrand: (brand: Brand) => void;
  onDeleteBrand: (id: string) => void;
}

export const CategoriesBrands: React.FC<CategoriesBrandsProps> = ({
  categories,
  brands,
  onAddCategory,
  onDeleteCategory,
  onAddBrand,
  onDeleteBrand,
}) => {
  const [newCatName, setNewCatName] = useState('');
  const [newCatCode, setNewCatCode] = useState('');
  const [newCatDesc, setNewCatDesc] = useState('');

  const [newBrandName, setNewBrandName] = useState('');
  const [newBrandOrigin, setNewBrandOrigin] = useState('');

  const handleCreateCategory = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCatName.trim()) return;
    const newCat: Category = {
      id: `cat-${Date.now()}`,
      name: newCatName.trim(),
      code: newCatCode.trim() || newCatName.substring(0, 3).toUpperCase(),
      description: newCatDesc.trim(),
    };
    onAddCategory(newCat);
    setNewCatName('');
    setNewCatCode('');
    setNewCatDesc('');
  };

  const handleCreateBrand = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newBrandName.trim()) return;
    const newBrand: Brand = {
      id: `brd-${Date.now()}`,
      name: newBrandName.trim(),
      origin: newBrandOrigin.trim() || 'Import',
    };
    onAddBrand(newBrand);
    setNewBrandName('');
    setNewBrandOrigin('');
  };

  return (
    <div className="space-y-6 animate-fade-in pb-12">
      
      {/* Header */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155]">
        <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
          Gestion des Catégories & Marques Équipementiers
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Organisez vos pièces détachées par familles (Freinage, Filtration, Moteur...) et équipementiers (Bosch, Valeo, Brembo...)
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Categories Column */}
        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-[#334155]">
            <h3 className="font-bold text-sm text-slate-100 flex items-center gap-2">
              <FolderTree className="w-4 h-4 text-blue-400" />
              Catégories de Pièces ({categories.length})
            </h3>
          </div>

          {/* New Category Form */}
          <form onSubmit={handleCreateCategory} className="p-3 bg-[#0f172a] rounded-lg space-y-2 border border-[#334155]">
            <div className="text-xs font-bold text-slate-300">Ajouter une Catégorie</div>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                required
                value={newCatName}
                onChange={(e) => setNewCatName(e.target.value)}
                placeholder="Nom (ex: Échappement)"
                className="px-3 py-1.5 text-xs bg-[#1e293b] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
              />
              <input
                type="text"
                value={newCatCode}
                onChange={(e) => setNewCatCode(e.target.value)}
                placeholder="Code (ex: ECH)"
                className="px-3 py-1.5 text-xs font-mono uppercase bg-[#1e293b] border border-[#334155] rounded-lg text-blue-400 focus:outline-none"
              />
            </div>
            <div className="flex gap-2">
              <input
                type="text"
                value={newCatDesc}
                onChange={(e) => setNewCatDesc(e.target.value)}
                placeholder="Description sommaire..."
                className="flex-1 px-3 py-1.5 text-xs bg-[#1e293b] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
              />
              <button
                type="submit"
                className="px-3 py-1.5 bg-blue-600 text-white font-bold text-xs rounded-lg hover:bg-blue-500 transition-colors flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Créer</span>
              </button>
            </div>
          </form>

          {/* Categories List */}
          <div className="space-y-2 flex-1 max-h-96 overflow-y-auto">
            {categories.map((cat) => (
              <div
                key={cat.id}
                className="p-3 bg-[#0f172a] rounded-lg border border-[#334155] flex items-center justify-between gap-3"
              >
                <div>
                  <div className="font-bold text-xs text-slate-100 flex items-center gap-2">
                    <span>{cat.name}</span>
                    <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-blue-500/10 text-blue-400 font-extrabold">
                      {cat.code}
                    </span>
                  </div>
                  {cat.description && (
                    <div className="text-[11px] text-slate-400 mt-0.5">
                      {cat.description}
                    </div>
                  )}
                </div>

                <button
                  onClick={() => {
                    if (confirm(`Supprimer la catégorie "${cat.name}" ?`)) {
                      onDeleteCategory(cat.id);
                    }
                  }}
                  className="p-1.5 hover:bg-red-500/10 text-slate-400 hover:text-red-400 rounded-lg transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Brands Column */}
        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-[#334155]">
            <h3 className="font-bold text-sm text-slate-100 flex items-center gap-2">
              <Store className="w-4 h-4 text-blue-400" />
              Marques & Équipementiers ({brands.length})
            </h3>
          </div>

          {/* New Brand Form */}
          <form onSubmit={handleCreateBrand} className="p-3 bg-[#0f172a] rounded-lg space-y-2 border border-[#334155]">
            <div className="text-xs font-bold text-slate-300">Ajouter un Équipementier</div>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                required
                value={newBrandName}
                onChange={(e) => setNewBrandName(e.target.value)}
                placeholder="Nom Marque (ex: Liqui Moly)"
                className="px-3 py-1.5 text-xs bg-[#1e293b] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
              />
              <input
                type="text"
                value={newBrandOrigin}
                onChange={(e) => setNewBrandOrigin(e.target.value)}
                placeholder="Origine (ex: Allemagne)"
                className="px-3 py-1.5 text-xs bg-[#1e293b] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
              />
            </div>
            <div className="flex justify-end">
              <button
                type="submit"
                className="px-4 py-1.5 bg-blue-600 text-white font-bold text-xs rounded-lg hover:bg-blue-500 transition-colors flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Ajouter Marque</span>
              </button>
            </div>
          </form>

          {/* Brands List */}
          <div className="space-y-2 flex-1 max-h-96 overflow-y-auto">
            {brands.map((brand) => (
              <div
                key={brand.id}
                className="p-3 bg-[#0f172a] rounded-lg border border-[#334155] flex items-center justify-between gap-3"
              >
                <div>
                  <div className="font-bold text-xs text-slate-100">
                    {brand.name}
                  </div>
                  {brand.origin && (
                    <div className="text-[11px] text-slate-400">
                      Origine: {brand.origin}
                    </div>
                  )}
                </div>

                <button
                  onClick={() => {
                    if (confirm(`Supprimer la marque "${brand.name}" ?`)) {
                      onDeleteBrand(brand.id);
                    }
                  }}
                  className="p-1.5 hover:bg-red-500/10 text-slate-400 hover:text-red-400 rounded-lg transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>

      </div>

    </div>
  );
};
