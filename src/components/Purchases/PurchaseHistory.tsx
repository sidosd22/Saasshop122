import { PackageCheck, Plus, Search, Store } from 'lucide-react';
import React, { useState } from 'react';
import { AutoPart, Purchase, PurchaseItem, StoreSettings, Supplier, User } from '../../types';

interface PurchaseHistoryProps {
  purchases: Purchase[];
  suppliers: Supplier[];
  parts: AutoPart[];
  currentUser: User;
  settings: StoreSettings;
  onCreatePurchase: (purchase: Purchase) => void;
}

export const PurchaseHistory: React.FC<PurchaseHistoryProps> = ({
  purchases,
  suppliers,
  parts,
  currentUser,
  settings,
  onCreatePurchase,
}) => {
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [selectedSupplierId, setSelectedSupplierId] = useState(suppliers[0]?.id || '');
  const [selectedPartId, setSelectedPartId] = useState(parts[0]?.id || '');
  const [qtyInput, setQtyInput] = useState<number>(10);
  const [purchasePriceInput, setPurchasePriceInput] = useState<number>(2000);
  const [items, setItems] = useState<PurchaseItem[]>([]);
  const [paidInput, setPaidInput] = useState<number>(0);
  const [notes, setNotes] = useState('');

  const handleAddItem = () => {
    const p = parts.find((pt) => pt.id === selectedPartId);
    if (!p) return;

    const newItem: PurchaseItem = {
      partId: p.id,
      partName: p.name,
      referenceOEM: p.referenceOEM,
      unitPurchasePrice: Number(purchasePriceInput),
      sellingPriceRetail: p.sellingPriceRetail,
      quantity: Number(qtyInput),
      totalPrice: Number(purchasePriceInput) * Number(qtyInput),
    };

    setItems([...items, newItem]);
  };

  const handleSavePurchase = () => {
    if (items.length === 0) return alert('Veuillez ajouter au moins un article');

    const supplier = suppliers.find((s) => s.id === selectedSupplierId);
    const totalAmount = items.reduce((sum, i) => sum + i.totalPrice, 0);
    const paid = Number(paidInput);
    const due = Math.max(0, totalAmount - paid);

    const newPurchase: Purchase = {
      id: `pur-${Date.now()}`,
      purchaseNumber: `ACH-${new Date().getFullYear()}-${Math.floor(100 + Math.random() * 900)}`,
      date: new Date().toISOString(),
      supplierId: selectedSupplierId,
      supplierName: supplier?.companyName || 'Fournisseur',
      items,
      totalAmount,
      paidAmount: paid,
      dueAmount: due,
      status: due === 0 ? 'recue' : 'partielle',
      createdByUserId: currentUser.id,
      notes,
    };

    onCreatePurchase(newPurchase);
    setIsAddModalOpen(false);
    setItems([]);
  };

  return (
    <div className="space-y-5 animate-fade-in pb-12">
      
      {/* Header */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            Achats Fournisseurs & Réapprovisionnement
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Saisie des factures d'achat fournisseurs pour alimenter le stock et recalculer les prix
          </p>
        </div>

        <button
          onClick={() => setIsAddModalOpen(true)}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg shadow-md transition-all"
        >
          <Plus className="w-4 h-4" />
          <span>Saisir une Facture d'Achat</span>
        </button>
      </div>

      {/* Purchases List */}
      <div className="bg-[#1e293b] rounded-xl border border-[#334155] shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#0f172a] text-slate-300 font-bold border-b border-[#334155] uppercase tracking-wider text-[11px]">
                <th className="p-3.5">N° Achat & Date</th>
                <th className="p-3.5">Fournisseur</th>
                <th className="p-3.5">Articles</th>
                <th className="p-3.5 text-right">Montant Total</th>
                <th className="p-3.5 text-right">Payé</th>
                <th className="p-3.5 text-right">Reste Dû</th>
                <th className="p-3.5 text-center">Statut</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#334155] text-slate-200">
              {purchases.map((pur) => (
                <tr key={pur.id} className="hover:bg-[#0f172a]/50">
                  <td className="p-3.5 font-bold text-slate-100">
                    <div>{pur.purchaseNumber}</div>
                    <div className="text-[10px] text-slate-400 font-normal">
                      {new Date(pur.date).toLocaleDateString('fr-FR')}
                    </div>
                  </td>

                  <td className="p-3.5 font-semibold text-slate-200">
                    {pur.supplierName}
                  </td>

                  <td className="p-3.5 text-slate-400">
                    {pur.items.length} produit(s)
                  </td>

                  <td className="p-3.5 text-right font-extrabold text-slate-100">
                    {pur.totalAmount.toLocaleString('fr-FR')} {settings.currencySymbol}
                  </td>

                  <td className="p-3.5 text-right text-emerald-400 font-bold">
                    {pur.paidAmount.toLocaleString('fr-FR')} DA
                  </td>

                  <td className="p-3.5 text-right text-red-400 font-bold">
                    {pur.dueAmount > 0 ? `${pur.dueAmount.toLocaleString('fr-FR')} DA` : '-'}
                  </td>

                  <td className="p-3.5 text-center">
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-400 uppercase">
                      {pur.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add Purchase Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
          <div className="bg-[#1e293b] border border-[#334155] rounded-xl max-w-2xl w-full p-6 space-y-4 text-slate-100">
            <h3 className="font-bold text-base text-slate-100">
              Nouvelle Facture d'Achat Fournisseur
            </h3>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-bold mb-1 text-slate-300">Fournisseur</label>
                <select
                  value={selectedSupplierId}
                  onChange={(e) => setSelectedSupplierId(e.target.value)}
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                >
                  {suppliers.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.companyName}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold mb-1 text-slate-300">Paiement Immédiat (DA)</label>
                <input
                  type="number"
                  value={paidInput}
                  onChange={(e) => setPaidInput(Number(e.target.value))}
                  className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>
            </div>

            {/* Add Part to Purchase Line */}
            <div className="p-3 bg-[#0f172a] rounded-lg space-y-2 border border-[#334155]">
              <div className="text-xs font-bold text-slate-300">Sélectionner Pièce & Quantité Reçue</div>
              <div className="grid grid-cols-3 gap-2">
                <select
                  value={selectedPartId}
                  onChange={(e) => setSelectedPartId(e.target.value)}
                  className="col-span-2 px-2 py-1.5 text-xs bg-[#1e293b] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                >
                  {parts.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} (OEM: {p.referenceOEM})
                    </option>
                  ))}
                </select>

                <input
                  type="number"
                  value={qtyInput}
                  onChange={(e) => setQtyInput(Number(e.target.value))}
                  placeholder="Qté"
                  className="px-2 py-1.5 text-xs bg-[#1e293b] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>

              <div className="flex gap-2">
                <input
                  type="number"
                  value={purchasePriceInput}
                  onChange={(e) => setPurchasePriceInput(Number(e.target.value))}
                  placeholder="Prix Achat Unitaire DA"
                  className="flex-1 px-2 py-1.5 text-xs bg-[#1e293b] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
                <button
                  type="button"
                  onClick={handleAddItem}
                  className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg"
                >
                  + Ajouter
                </button>
              </div>
            </div>

            {/* Added Items List */}
            <div className="space-y-1 max-h-36 overflow-y-auto">
              {items.map((it, idx) => (
                <div key={idx} className="p-2 bg-[#0f172a] rounded border border-[#334155] flex justify-between text-xs">
                  <span>{it.partName} x {it.quantity}</span>
                  <span className="font-bold text-blue-400">{it.totalPrice.toLocaleString('fr-FR')} DA</span>
                </div>
              ))}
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
                type="button"
                onClick={handleSavePurchase}
                className="px-5 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg"
              >
                Enregistrer l'Achat
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
