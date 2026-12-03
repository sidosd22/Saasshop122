import { AlertCircle, AlertTriangle, ArrowUpRight, BarChart3, Brain, CheckCircle2, CircleDollarSign, PackageCheck, PieChart, RefreshCw, ShoppingCart, Sparkles, TrendingUp, Wallet } from 'lucide-react';
import React, { useMemo, useState } from 'react';
import { AutoPart, Purchase, Sale, StoreSettings } from '../../types';

interface ReportsStatsProps {
  sales: Sale[];
  purchases: Purchase[];
  parts: AutoPart[];
  settings: StoreSettings;
}

export const ReportsStats: React.FC<ReportsStatsProps> = ({
  sales,
  purchases,
  parts,
  settings,
}) => {
  const [analysisFilter, setAnalysisFilter] = useState<'all' | 'critical' | 'dormant' | 'top'>('all');

  // Financial Totals
  const totalSalesRevenue = useMemo(() => sales.reduce((sum, s) => sum + s.totalAmount, 0), [sales]);
  const totalPurchasesCost = useMemo(() => purchases.reduce((sum, p) => sum + p.totalAmount, 0), [purchases]);
  const totalDiscountsGiven = useMemo(() => sales.reduce((sum, s) => sum + s.discountTotal, 0), [sales]);

  // Total inventory asset valuation (Valuation au prix d'achat)
  const totalInventoryValuation = useMemo(() => {
    return parts.reduce((sum, p) => sum + p.purchasePrice * p.stockQuantity, 0);
  }, [parts]);

  // Total estimated gross profit
  const totalEstimatedProfit = useMemo(() => {
    return sales.reduce((sum, sale) => {
      const saleProfit = sale.items.reduce((itemSum, item) => {
        const profitPerUnit = item.unitPrice - item.purchasePrice;
        return itemSum + profitPerUnit * item.quantity;
      }, 0);
      return sum + saleProfit - (sale.discountTotal || 0);
    }, 0);
  }, [sales]);

  // Profit Margin Percentage
  const grossMarginPercent = totalSalesRevenue > 0 ? ((totalEstimatedProfit / totalSalesRevenue) * 100).toFixed(1) : '0';

  // --- ANALYSE INTELLIGENTE DU STOCK ---
  // Map sales quantity per part
  const partSalesMap = useMemo(() => {
    const map = new Map<string, { qty: number; revenue: number }>();
    sales.forEach((s) => {
      s.items.forEach((item) => {
        const current = map.get(item.partId) || { qty: 0, revenue: 0 };
        map.set(item.partId, {
          qty: current.qty + item.quantity,
          revenue: current.revenue + item.totalPrice,
        });
      });
    });
    return map;
  }, [sales]);

  // 1. Critical & Low stock parts
  const criticalParts = useMemo(() => {
    return parts.filter((p) => p.stockQuantity <= p.minStockAlert);
  }, [parts]);

  const outOfStockParts = useMemo(() => {
    return parts.filter((p) => p.stockQuantity === 0);
  }, [parts]);

  // Estimated restock cost to reach optimal inventory level
  const estimatedRestockCost = useMemo(() => {
    return criticalParts.reduce((sum, p) => {
      const targetQty = Math.max(10, p.minStockAlert * 3);
      const qtyToBuy = Math.max(0, targetQty - p.stockQuantity);
      return sum + qtyToBuy * p.purchasePrice;
    }, 0);
  }, [criticalParts]);

  // 2. Top Selling Parts (Fast Moving)
  const topSellingParts = useMemo(() => {
    return parts
      .map((p) => {
        const stats = partSalesMap.get(p.id) || { qty: 0, revenue: 0 };
        return { part: p, qtySold: stats.qty, revenue: stats.revenue };
      })
      .filter((item) => item.qtySold > 0)
      .sort((a, b) => b.qtySold - a.qtySold)
      .slice(0, 5);
  }, [parts, partSalesMap]);

  // 3. Dormant / Slow Moving Stock (Capital Immobilisé sans vente)
  const dormantParts = useMemo(() => {
    return parts
      .filter((p) => {
        const stats = partSalesMap.get(p.id);
        return (!stats || stats.qty === 0) && p.stockQuantity > 3;
      })
      .map((p) => ({
        part: p,
        tiedCapital: p.purchasePrice * p.stockQuantity,
      }))
      .sort((a, b) => b.tiedCapital - a.tiedCapital);
  }, [parts, partSalesMap]);

  const totalDormantCapital = useMemo(() => {
    return dormantParts.reduce((sum, item) => sum + item.tiedCapital, 0);
  }, [dormantParts]);

  return (
    <div className="space-y-6 animate-fade-in pb-12">
      
      {/* Header */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            Rapports Financiers & Analyse Intelligente du Stock
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Bilan du Chiffre d'Affaires, marges brutes, valorisation du stock et optimisations de réapprovisionnement
          </p>
        </div>
        <div className="flex items-center gap-2 bg-blue-500/10 border border-blue-500/20 px-3 py-1.5 rounded-lg text-xs font-semibold text-blue-400">
          <Sparkles className="w-4 h-4 text-blue-400 animate-pulse" />
          <span>Analyse en temps réel active</span>
        </div>
      </div>

      {/* High-level metrics grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        
        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] shadow-sm">
          <div className="text-xs font-bold uppercase text-slate-400 mb-1">Chiffre d'Affaires Total (Ventes)</div>
          <div className="text-2xl font-extrabold text-emerald-400">
            {totalSalesRevenue.toLocaleString('fr-FR')} <span className="text-sm font-semibold">{settings.currencySymbol}</span>
          </div>
        </div>

        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] shadow-sm">
          <div className="text-xs font-bold uppercase text-slate-400 mb-1">Marge Brute Totale</div>
          <div className="text-2xl font-extrabold text-blue-400">
            {totalEstimatedProfit.toLocaleString('fr-FR')} <span className="text-sm font-semibold">{settings.currencySymbol}</span>
          </div>
          <div className="text-xs text-slate-400 mt-1">Taux de Marge: <b className="text-slate-200">{grossMarginPercent}%</b></div>
        </div>

        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] shadow-sm">
          <div className="text-xs font-bold uppercase text-slate-400 mb-1">Achats Fournisseurs Total</div>
          <div className="text-2xl font-extrabold text-indigo-400">
            {totalPurchasesCost.toLocaleString('fr-FR')} <span className="text-sm font-semibold">{settings.currencySymbol}</span>
          </div>
        </div>

        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] shadow-sm">
          <div className="text-xs font-bold uppercase text-slate-400 mb-1">Valorisation Actuelle du Stock</div>
          <div className="text-2xl font-extrabold text-purple-400">
            {totalInventoryValuation.toLocaleString('fr-FR')} <span className="text-sm font-semibold">{settings.currencySymbol}</span>
          </div>
          <div className="text-xs text-slate-400 mt-1">Valeur marchande au prix d'achat</div>
        </div>

      </div>

      {/* SECTION: ANALYSE INTELLIGENTE DU STOCK */}
      <div className="bg-[#1e293b] p-6 rounded-xl border border-[#334155] shadow-sm space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#334155] pb-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-blue-600/20 text-blue-400 rounded-xl border border-blue-500/30">
              <Brain className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-base text-slate-100 flex items-center gap-2">
                Analyse Intelligente du Stock & Recommandations
              </h3>
              <p className="text-xs text-slate-400">
                Diagnostic automatique de la rotation des pièces, ruptures imminentes et capital dormant
              </p>
            </div>
          </div>

          {/* Filter Pills */}
          <div className="flex items-center gap-1.5 bg-[#0f172a] p-1 rounded-xl border border-[#334155] text-xs font-medium">
            <button
              type="button"
              onClick={() => setAnalysisFilter('all')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                analysisFilter === 'all'
                  ? 'bg-blue-600 text-white font-bold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Vue Globale
            </button>
            <button
              type="button"
              onClick={() => setAnalysisFilter('critical')}
              className={`px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1 ${
                analysisFilter === 'critical'
                  ? 'bg-amber-600 text-white font-bold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <span>Abonnement Réassort</span>
              {criticalParts.length > 0 && (
                <span className="bg-amber-400/20 text-amber-300 text-[10px] font-extrabold px-1.5 py-0.2 rounded-full">
                  {criticalParts.length}
                </span>
              )}
            </button>
            <button
              type="button"
              onClick={() => setAnalysisFilter('dormant')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                analysisFilter === 'dormant'
                  ? 'bg-rose-600 text-white font-bold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Stock Dormant
            </button>
            <button
              type="button"
              onClick={() => setAnalysisFilter('top')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                analysisFilter === 'top'
                  ? 'bg-emerald-600 text-white font-bold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Top Rotation
            </button>
          </div>
        </div>

        {/* Diagnostic KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 bg-[#0f172a] rounded-xl border border-amber-500/20 space-y-2">
            <div className="flex items-center justify-between text-amber-400 text-xs font-bold uppercase">
              <span className="flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4" />
                Ruptures & Alerte Stock
              </span>
              <span className="text-lg font-extrabold">{criticalParts.length} réf.</span>
            </div>
            <p className="text-xs text-slate-400">
              {outOfStockParts.length} pièces en rupture totale, {criticalParts.length - outOfStockParts.length} sous le seuil d'alerte.
            </p>
            <div className="text-xs font-bold text-slate-300 pt-1 border-t border-[#334155]/60 flex justify-between">
              <span>Budget Réassort Estimé:</span>
              <span className="text-amber-400 font-extrabold">{estimatedRestockCost.toLocaleString('fr-FR')} {settings.currencySymbol}</span>
            </div>
          </div>

          <div className="p-4 bg-[#0f172a] rounded-xl border border-rose-500/20 space-y-2">
            <div className="flex items-center justify-between text-rose-400 text-xs font-bold uppercase">
              <span className="flex items-center gap-1.5">
                <RefreshCw className="w-4 h-4" />
                Capital Immobilisé (Dormant)
              </span>
              <span className="text-lg font-extrabold">{dormantParts.length} réf.</span>
            </div>
            <p className="text-xs text-slate-400">
              Pièces avec stock disponible mais aucune vente enregistrée.
            </p>
            <div className="text-xs font-bold text-slate-300 pt-1 border-t border-[#334155]/60 flex justify-between">
              <span>Valeur Immobilisée:</span>
              <span className="text-rose-400 font-extrabold">{totalDormantCapital.toLocaleString('fr-FR')} {settings.currencySymbol}</span>
            </div>
          </div>

          <div className="p-4 bg-[#0f172a] rounded-xl border border-emerald-500/20 space-y-2">
            <div className="flex items-center justify-between text-emerald-400 text-xs font-bold uppercase">
              <span className="flex items-center gap-1.5">
                <TrendingUp className="w-4 h-4" />
                Meilleures Ventes (Top Rotation)
              </span>
              <span className="text-lg font-extrabold">{topSellingParts.length} réf.</span>
            </div>
            <p className="text-xs text-slate-400">
              Articles à plus fort volume de vente nécessitant une surveillance prioritaire.
            </p>
            <div className="text-xs font-bold text-slate-300 pt-1 border-t border-[#334155]/60 flex justify-between">
              <span>Chiffre Généré (Top 5):</span>
              <span className="text-emerald-400 font-extrabold">
                {topSellingParts.reduce((sum, item) => sum + item.revenue, 0).toLocaleString('fr-FR')} {settings.currencySymbol}
              </span>
            </div>
          </div>
        </div>

        {/* Detailed Filtered Tables / Lists */}
        {(analysisFilter === 'all' || analysisFilter === 'critical') && (
          <div className="space-y-3 pt-2">
            <h4 className="text-xs font-bold uppercase text-amber-400 tracking-wider flex items-center gap-2">
              <AlertCircle className="w-4 h-4" />
              Recommandation de Commande Réassort Urgent ({criticalParts.length} Références)
            </h4>

            {criticalParts.length === 0 ? (
              <div className="p-4 bg-[#0f172a] rounded-lg border border-[#334155] text-xs text-emerald-400 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4" />
                Toutes vos pièces auto sont au-dessus de leur seuil d'alerte de stock. Aucun réassort urgent requis !
              </div>
            ) : (
              <div className="overflow-x-auto rounded-xl border border-[#334155]">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="bg-[#0f172a] text-slate-400 font-bold uppercase text-[11px] border-b border-[#334155]">
                    <tr>
                      <th className="py-2.5 px-3">Désignation & Ref OEM</th>
                      <th className="py-2.5 px-3">Stock Actuel</th>
                      <th className="py-2.5 px-3">Seuil Alerte</th>
                      <th className="py-2.5 px-3">Qté Recommandée</th>
                      <th className="py-2.5 px-3 text-right">Prix Achat Unitaire</th>
                      <th className="py-2.5 px-3 text-right">Coût Est. Réassort</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#334155]/50 bg-[#1e293b]">
                    {criticalParts.map((part) => {
                      const targetQty = Math.max(10, part.minStockAlert * 3);
                      const recQty = Math.max(0, targetQty - part.stockQuantity);
                      const cost = recQty * part.purchasePrice;

                      return (
                        <tr key={part.id} className="hover:bg-slate-800/50 transition-colors">
                          <td className="py-2.5 px-3 font-semibold text-slate-100">
                            <div>{part.name}</div>
                            <div className="text-[10px] text-slate-400 font-mono">OEM: {part.referenceOEM}</div>
                          </td>
                          <td className="py-2.5 px-3">
                            <span
                              className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                                part.stockQuantity === 0
                                  ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                                  : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                              }`}
                            >
                              {part.stockQuantity} {part.unit || 'U'}
                            </span>
                          </td>
                          <td className="py-2.5 px-3 text-slate-400">{part.minStockAlert} {part.unit || 'U'}</td>
                          <td className="py-2.5 px-3 font-bold text-blue-400">+{recQty} {part.unit || 'U'}</td>
                          <td className="py-2.5 px-3 text-right">{part.purchasePrice.toLocaleString('fr-FR')} {settings.currencySymbol}</td>
                          <td className="py-2.5 px-3 text-right font-extrabold text-amber-400">
                            {cost.toLocaleString('fr-FR')} {settings.currencySymbol}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {(analysisFilter === 'all' || analysisFilter === 'dormant') && (
          <div className="space-y-3 pt-2">
            <h4 className="text-xs font-bold uppercase text-rose-400 tracking-wider flex items-center gap-2">
              <RefreshCw className="w-4 h-4" />
              Analyse du Stock Dormant & Capital Immobilisé ({dormantParts.length} Références)
            </h4>

            {dormantParts.length === 0 ? (
              <div className="p-4 bg-[#0f172a] rounded-lg border border-[#334155] text-xs text-slate-400">
                Aucun sur-stock dormant détecté. La rotation de votre stock est optimale !
              </div>
            ) : (
              <div className="overflow-x-auto rounded-xl border border-[#334155]">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="bg-[#0f172a] text-slate-400 font-bold uppercase text-[11px] border-b border-[#334155]">
                    <tr>
                      <th className="py-2.5 px-3">Pièce Auto</th>
                      <th className="py-2.5 px-3">Emplacement</th>
                      <th className="py-2.5 px-3">Quantité en Stock</th>
                      <th className="py-2.5 px-3 text-right">Prix Achat</th>
                      <th className="py-2.5 px-3 text-right">Capital Immobilisé</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#334155]/50 bg-[#1e293b]">
                    {dormantParts.slice(0, 8).map(({ part, tiedCapital }) => (
                      <tr key={part.id} className="hover:bg-slate-800/50 transition-colors">
                        <td className="py-2.5 px-3 font-semibold text-slate-100">
                          <div>{part.name}</div>
                          <div className="text-[10px] text-slate-400 font-mono">OEM: {part.referenceOEM}</div>
                        </td>
                        <td className="py-2.5 px-3 text-slate-400">{part.locationShelf || 'N/A'}</td>
                        <td className="py-2.5 px-3 font-bold text-slate-200">{part.stockQuantity} {part.unit || 'U'}</td>
                        <td className="py-2.5 px-3 text-right">{part.purchasePrice.toLocaleString('fr-FR')} {settings.currencySymbol}</td>
                        <td className="py-2.5 px-3 text-right font-extrabold text-rose-400">
                          {tiedCapital.toLocaleString('fr-FR')} {settings.currencySymbol}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {(analysisFilter === 'all' || analysisFilter === 'top') && (
          <div className="space-y-3 pt-2">
            <h4 className="text-xs font-bold uppercase text-emerald-400 tracking-wider flex items-center gap-2">
              <TrendingUp className="w-4 h-4" />
              Top 5 des Pièces les Plus Vendues (Forte Rotation)
            </h4>

            {topSellingParts.length === 0 ? (
              <div className="p-4 bg-[#0f172a] rounded-lg border border-[#334155] text-xs text-slate-400">
                Aucune vente enregistrée pour le moment pour établir le classement.
              </div>
            ) : (
              <div className="overflow-x-auto rounded-xl border border-[#334155]">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="bg-[#0f172a] text-slate-400 font-bold uppercase text-[11px] border-b border-[#334155]">
                    <tr>
                      <th className="py-2.5 px-3">Rang & Pièce</th>
                      <th className="py-2.5 px-3">Catégorie</th>
                      <th className="py-2.5 px-3">Volume Vendu</th>
                      <th className="py-2.5 px-3">Stock Restant</th>
                      <th className="py-2.5 px-3 text-right">Chiffre d'Affaires Généré</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#334155]/50 bg-[#1e293b]">
                    {topSellingParts.map(({ part, qtySold, revenue }, idx) => (
                      <tr key={part.id} className="hover:bg-slate-800/50 transition-colors">
                        <td className="py-2.5 px-3 font-semibold text-slate-100 flex items-center gap-2">
                          <span className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-400 text-[10px] font-bold flex items-center justify-center border border-emerald-500/30">
                            #{idx + 1}
                          </span>
                          <div>
                            <div>{part.name}</div>
                            <div className="text-[10px] text-slate-400 font-mono">OEM: {part.referenceOEM}</div>
                          </div>
                        </td>
                        <td className="py-2.5 px-3 text-slate-400">{part.categoryName || 'Standard'}</td>
                        <td className="py-2.5 px-3 font-extrabold text-emerald-400">{qtySold} unités</td>
                        <td className="py-2.5 px-3 text-slate-300">{part.stockQuantity} {part.unit || 'U'}</td>
                        <td className="py-2.5 px-3 text-right font-extrabold text-emerald-400">
                          {revenue.toLocaleString('fr-FR')} {settings.currencySymbol}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Summary Breakdown Cards */}
      <div className="bg-[#1e293b] p-6 rounded-xl border border-[#334155] shadow-sm space-y-4">
        <h3 className="font-bold text-sm text-slate-100 flex items-center gap-2">
          <BarChart3 className="w-4 h-4 text-blue-400" />
          Synthèse des Ventes & Remises
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 bg-[#0f172a] rounded-lg border border-[#334155] space-y-1">
            <div className="text-xs text-slate-400">Nombre de Factures Générées</div>
            <div className="text-xl font-bold text-slate-100">{sales.length} factures</div>
          </div>

          <div className="p-4 bg-[#0f172a] rounded-lg border border-[#334155] space-y-1">
            <div className="text-xs text-slate-400">Total des Remises Accordées</div>
            <div className="text-xl font-bold text-amber-400">{totalDiscountsGiven.toLocaleString('fr-FR')} {settings.currencySymbol}</div>
          </div>

          <div className="p-4 bg-[#0f172a] rounded-lg border border-[#334155] space-y-1">
            <div className="text-xs text-slate-400">Panier Moyen par Vente</div>
            <div className="text-xl font-bold text-blue-400">
              {sales.length > 0 ? Math.round(totalSalesRevenue / sales.length).toLocaleString('fr-FR') : 0} {settings.currencySymbol}
            </div>
          </div>
        </div>
      </div>

    </div>
  );
};

