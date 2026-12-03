import { CheckCircle2, Phone, Plus, Search, Store } from 'lucide-react';
import React, { useState } from 'react';
import { StoreSettings, Supplier } from '../../types';

interface SuppliersProps {
  suppliers: Supplier[];
  settings: StoreSettings;
  onAddSupplier: (supplier: Supplier) => void;
  onPaySupplierDebt: (supplierId: string, amountPaid: number) => void;
}

export const Suppliers: React.FC<SuppliersProps> = ({
  suppliers,
  settings,
  onAddSupplier,
  onPaySupplierDebt,
}) => {
  const [search, setSearch] = useState('');
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [companyName, setCompanyName] = useState('');
  const [contactPerson, setContactPerson] = useState('');
  const [phone, setPhone] = useState('');
  const [city, setCity] = useState('Alger');
  const [address, setAddress] = useState('');

  const filteredSuppliers = suppliers.filter(
    (s) =>
      s.companyName.toLowerCase().includes(search.toLowerCase()) ||
      s.phone.includes(search) ||
      (s.city && s.city.toLowerCase().includes(search.toLowerCase()))
  );

  const handleCreateSupplier = (e: React.FormEvent) => {
    e.preventDefault();
    if (!companyName.trim() || !phone.trim()) return;

    const newSup: Supplier = {
      id: `sup-${Date.now()}`,
      companyName: companyName.trim(),
      contactPerson: contactPerson.trim(),
      phone: phone.trim(),
      address: address.trim(),
      city: city.trim(),
      debt: 0,
      createdAt: new Date().toISOString(),
    };

    onAddSupplier(newSup);
    setIsAddModalOpen(false);
    setCompanyName('');
    setPhone('');
  };

  return (
    <div className="space-y-5 animate-fade-in pb-12">
      
      {/* Header */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            Gestion des Fournisseurs & Importateurs
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Répertoire des fournisseurs de pièces auto et suivi des dettes d'approvisionnement
          </p>
        </div>

        <button
          onClick={() => setIsAddModalOpen(true)}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg shadow-md transition-all"
        >
          <Plus className="w-4 h-4" />
          <span>Nouveau Fournisseur</span>
        </button>
      </div>

      {/* Suppliers Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredSuppliers.map((sup) => (
          <div
            key={sup.id}
            className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col justify-between space-y-3"
          >
            <div>
              <div className="font-bold text-sm text-slate-100">
                {sup.companyName}
              </div>

              {sup.contactPerson && (
                <div className="text-xs text-slate-400 mt-1">
                  Contact: {sup.contactPerson}
                </div>
              )}

              <div className="flex items-center gap-2 text-xs text-slate-400 mt-2">
                <Phone className="w-3.5 h-3.5 text-blue-400" />
                <span>{sup.phone}</span>
              </div>

              <div className="text-xs text-slate-400 mt-1">
                {sup.address}, {sup.city || 'Algérie'}
              </div>
            </div>

            {/* Debt Badge */}
            <div className="pt-3 border-t border-[#334155] flex items-center justify-between">
              <div>
                <div className="text-[10px] text-slate-400 font-semibold">Dette envers le fournisseur</div>
                <div
                  className={`font-extrabold text-sm ${
                    sup.debt > 0 ? 'text-red-400' : 'text-emerald-400'
                  }`}
                >
                  {sup.debt.toLocaleString('fr-FR')} {settings.currencySymbol}
                </div>
              </div>

              {sup.debt > 0 && (
                <button
                  onClick={() => {
                    const extra = prompt(`Paiement de dette à ${sup.companyName}. Montant du versé (DA):`);
                    if (extra && Number(extra) > 0) {
                      onPaySupplierDebt(sup.id, Number(extra));
                    }
                  }}
                  className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg flex items-center gap-1 shadow-sm"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Payer</span>
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Add Supplier Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
          <form
            onSubmit={handleCreateSupplier}
            className="bg-[#1e293b] border border-[#334155] rounded-xl max-w-md w-full p-6 space-y-4 text-slate-100"
          >
            <h3 className="font-bold text-base text-slate-100">
              Nouveau Fournisseur
            </h3>

            <div>
              <label className="block text-xs font-bold mb-1 text-slate-300">Société / Importateur *</label>
              <input
                type="text"
                required
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="ex: SARL Auto Import Alger"
                className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
              />
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-bold mb-1 text-slate-300">Téléphone *</label>
                <input
                  type="text"
                  required
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="023 45 67 89"
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold mb-1 text-slate-300">Contact Référent</label>
                <input
                  type="text"
                  value={contactPerson}
                  onChange={(e) => setContactPerson(e.target.value)}
                  placeholder="ex: M. Karim Ouali"
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-bold mb-1 text-slate-300">Wilaya / Ville</label>
                <input
                  type="text"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  placeholder="ex: Alger"
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold mb-1 text-slate-300">Adresse / ZI</label>
                <input
                  type="text"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="ex: ZI Rouiba"
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>
            </div>

            <div className="pt-3 border-t border-[#334155] flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setIsAddModalOpen(false)}
                className="px-4 py-2 bg-[#0f172a] border border-[#334155] text-xs font-bold rounded-lg text-slate-300 hover:bg-[#334155]"
              >
                Annuler
              </button>
              <button
                type="submit"
                className="px-5 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg"
              >
                Créer Fournisseur
              </button>
            </div>
          </form>
        </div>
      )}

    </div>
  );
};
