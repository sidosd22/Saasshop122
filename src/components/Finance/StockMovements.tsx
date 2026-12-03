import { ArrowDownUp, Search } from 'lucide-react';
import React, { useState } from 'react';
import { StockMovement } from '../../types';

interface StockMovementsProps {
  movements: StockMovement[];
}

export const StockMovements: React.FC<StockMovementsProps> = ({ movements }) => {
  const [search, setSearch] = useState('');

  const filtered = movements.filter(
    (m) =>
      m.partName.toLowerCase().includes(search.toLowerCase()) ||
      m.referenceOEM.toLowerCase().includes(search.toLowerCase()) ||
      m.performedBy.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-5 animate-fade-in pb-12">
      
      {/* Header */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155]">
        <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
          Journal Audit des Mouvements de Stock
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Traçabilité complète des entrées d'achat, sorties de vente, retours et ajustements
        </p>
      </div>

      {/* Search */}
      <div className="bg-[#1e293b] p-4 rounded-xl border border-[#334155]">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Rechercher par nom de pièce, référence OEM ou opérateur..."
            className="w-full pl-9 pr-3 py-2 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-lg text-slate-100 placeholder-slate-400 focus:outline-none"
          />
        </div>
      </div>

      {/* Movements Table */}
      <div className="bg-[#1e293b] rounded-xl border border-[#334155] shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#0f172a] text-slate-300 font-bold border-b border-[#334155] uppercase tracking-wider text-[11px]">
                <th className="p-3.5">Date & Heure</th>
                <th className="p-3.5">Pièce Auto & OEM</th>
                <th className="p-3.5">Type de Mouvement</th>
                <th className="p-3.5 text-center">Variation</th>
                <th className="p-3.5 text-center">Ancien → Nouveau Stock</th>
                <th className="p-3.5">Opérateur</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#334155] text-slate-200">
              {filtered.map((m) => {
                const isPositive = m.quantityChange > 0;

                return (
                  <tr key={m.id} className="hover:bg-[#0f172a]/50">
                    <td className="p-3.5 font-bold text-slate-100">
                      {new Date(m.date).toLocaleDateString('fr-FR')} {new Date(m.date).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}
                    </td>

                    <td className="p-3.5 font-semibold text-slate-200">
                      <div>{m.partName}</div>
                      <div className="text-[10px] text-blue-400 font-mono">OEM: {m.referenceOEM}</div>
                    </td>

                    <td className="p-3.5">
                      <span className="font-semibold capitalize text-slate-300">
                        {m.type.replace('_', ' ')}
                      </span>
                    </td>

                    <td className="p-3.5 text-center font-extrabold text-sm">
                      <span className={isPositive ? 'text-emerald-400' : 'text-red-400'}>
                        {isPositive ? '+' : ''}{m.quantityChange}
                      </span>
                    </td>

                    <td className="p-3.5 text-center text-slate-400 font-mono">
                      {m.previousStock} → <b className="text-slate-100">{m.newStock}</b>
                    </td>

                    <td className="p-3.5 text-slate-400">
                      {m.performedBy}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

    </div>
  );
};
