import { CheckCircle2, Phone, Plus, PlusCircle, Search, UserCheck, Users } from 'lucide-react';
import React, { useState } from 'react';
import { Customer, StoreSettings } from '../../types';

interface CustomersProps {
  customers: Customer[];
  settings: StoreSettings;
  onAddCustomer: (customer: Customer) => void;
  onSettleCustomerDebt: (customerId: string, amountPaid: number) => void;
  onAddCustomerDebt: (customerId: string, amount: number) => void;
}

export const Customers: React.FC<CustomersProps> = ({
  customers,
  settings,
  onAddCustomer,
  onSettleCustomerDebt,
  onAddCustomerDebt,
}) => {
  const [search, setSearch] = useState('');
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [city, setCity] = useState('Alger');
  const [address, setAddress] = useState('');
  const [type, setType] = useState<'particulier' | 'garage' | 'revendeur'>('garage');
  const [initialDebt, setInitialDebt] = useState('');

  const filteredCustomers = customers.filter(
    (c) =>
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.phone.includes(search) ||
      (c.city && c.city.toLowerCase().includes(search.toLowerCase()))
  );

  const handleCreateCustomer = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !phone.trim()) return;

    const debtValue = initialDebt.trim() ? Number(initialDebt) : 0;
    const newCust: Customer = {
      id: `cust-${Date.now()}`,
      name: name.trim(),
      phone: phone.trim(),
      address: address.trim(),
      city: city.trim(),
      type,
      debt: isNaN(debtValue) ? 0 : debtValue,
      totalPurchases: 0,
      createdAt: new Date().toISOString(),
    };

    onAddCustomer(newCust);
    setIsAddModalOpen(false);
    setName('');
    setPhone('');
    setInitialDebt('');
  };

  return (
    <div className="space-y-5 animate-fade-in pb-12">
      
      {/* Header */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            Gestion des Clients & Crédits Garagistes
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Fichier clients, suivi des dettes en DZD et historiques d'achats
          </p>
        </div>

        <button
          onClick={() => setIsAddModalOpen(true)}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg shadow-md transition-all"
        >
          <Plus className="w-4 h-4" />
          <span>Nouveau Client</span>
        </button>
      </div>

      {/* Search Input */}
      <div className="bg-[#1e293b] p-4 rounded-xl border border-[#334155]">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Rechercher par nom, téléphone, ville (ex: Garage El Bahdja, 0555...)"
            className="w-full pl-9 pr-3 py-2 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-lg text-slate-100 placeholder-slate-400 focus:outline-none"
          />
        </div>
      </div>

      {/* Customers Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredCustomers.map((cust) => (
          <div
            key={cust.id}
            className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col justify-between space-y-3"
          >
            <div>
              <div className="flex items-start justify-between gap-2">
                <div className="font-bold text-sm text-slate-100">
                  {cust.name}
                </div>
                <span
                  className={`text-[10px] font-extrabold px-2 py-0.5 rounded uppercase ${
                    cust.type === 'garage'
                      ? 'bg-purple-500/20 text-purple-300'
                      : cust.type === 'revendeur'
                      ? 'bg-blue-500/20 text-blue-300'
                      : 'bg-emerald-500/20 text-emerald-300'
                  }`}
                >
                  {cust.type}
                </span>
              </div>

              <div className="flex items-center gap-2 text-xs text-slate-400 mt-2">
                <Phone className="w-3.5 h-3.5 text-blue-400" />
                <span>{cust.phone}</span>
              </div>

              <div className="text-xs text-slate-400 mt-1">
                {cust.address}, {cust.city || 'Algérie'}
              </div>
            </div>

            {/* Debt Badge */}
            <div className="pt-3 border-t border-[#334155] flex items-center justify-between">
              <div>
                <div className="text-[10px] text-slate-400 font-semibold">Solde Dû (Crédit)</div>
                <div
                  className={`font-extrabold text-sm ${
                    cust.debt > 0 ? 'text-red-400' : 'text-emerald-400'
                  }`}
                >
                  {cust.debt.toLocaleString('fr-FR')} {settings.currencySymbol}
                </div>
              </div>

              <div className="flex items-center gap-1.5">
                <button
                  onClick={() => {
                    const extra = prompt(`Ajouter une dette pour ${cust.name}. Montant de la dette (DA):`);
                    if (extra && Number(extra) > 0) {
                      onAddCustomerDebt(cust.id, Number(extra));
                    }
                  }}
                  className="px-2.5 py-1.5 bg-red-600/20 hover:bg-red-600/30 text-red-300 border border-red-500/30 font-bold text-xs rounded-lg flex items-center gap-1 transition-all shadow-sm"
                >
                  <PlusCircle className="w-3.5 h-3.5" />
                  <span>Ajouter une dette</span>
                </button>

                {cust.debt > 0 && (
                  <button
                    onClick={() => {
                      const extra = prompt(`Règlement de dette pour ${cust.name}. Montant du versement (DA):`);
                      if (extra && Number(extra) > 0) {
                        onSettleCustomerDebt(cust.id, Number(extra));
                      }
                    }}
                    className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-lg flex items-center gap-1 shadow-sm"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Encaisser</span>
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Add Customer Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
          <form
            onSubmit={handleCreateCustomer}
            className="bg-[#1e293b] border border-[#334155] rounded-xl max-w-md w-full p-6 space-y-4 text-slate-100"
          >
            <h3 className="font-bold text-base text-slate-100">
              Nouveau Client
            </h3>

            <div>
              <label className="block text-xs font-bold mb-1 text-slate-300">Nom / Garage / Société *</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="ex: Garage Auto Express"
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
                  placeholder="0550 12 34 56"
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold mb-1 text-slate-300">Type Client</label>
                <select
                  value={type}
                  onChange={(e) => setType(e.target.value as any)}
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                >
                  <option value="garage">Garage Auto</option>
                  <option value="revendeur">Revendeur</option>
                  <option value="particulier">Particulier</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-bold mb-1 text-slate-300">Wilaya / Ville</label>
                <input
                  type="text"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  placeholder="ex: Oran"
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold mb-1 text-slate-300">Adresse</label>
                <input
                  type="text"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="ex: ZI Es-Senia"
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold mb-1 text-slate-300">
                Solde initial (DA) <span className="text-slate-500 font-normal">(optionnel)</span>
              </label>
              <input
                type="number"
                min="0"
                value={initialDebt}
                onChange={(e) => setInitialDebt(e.target.value)}
                placeholder="0"
                className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
              />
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
                Créer Client
              </button>
            </div>
          </form>
        </div>
      )}

    </div>
  );
};
