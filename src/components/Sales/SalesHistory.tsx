import {
  CheckCircle2,
  Download,
  Eye,
  FileText,
  Filter,
  Receipt,
  RotateCcw,
  Search,
  UserCheck
} from 'lucide-react';
import React, { useMemo, useState } from 'react';
import { generateInvoicePDF } from '../../lib/pdfGenerator';
import { Sale, StoreSettings } from '../../types';
import { formatDA } from '../../lib/format';
import { useLanguage } from '../../context/LanguageContext';

interface SalesHistoryProps {
  sales: Sale[];
  settings: StoreSettings;
  onSettleDebt: (saleId: string, paidMore: number) => void;
  onProcessReturn: (sale: Sale, returnedItemId?: string, qty?: number, reason?: string) => void;
}

export const SalesHistory: React.FC<SalesHistoryProps> = ({
  sales,
  settings,
  onSettleDebt,
  onProcessReturn,
}) => {
  const { t } = useLanguage();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'payee' | 'partielle' | 'credit'>('all');
  const [selectedSaleDetail, setSelectedSaleDetail] = useState<Sale | null>(null);

  const filteredSales = useMemo(() => {
    return sales.filter((s) => {
      const q = search.toLowerCase().trim();
      const matchesSearch =
        !q ||
        s.invoiceNumber.toLowerCase().includes(q) ||
        s.customerName.toLowerCase().includes(q) ||
        s.items.some((i) => i.partName.toLowerCase().includes(q) || i.referenceOEM.toLowerCase().includes(q));

      const matchesStatus = statusFilter === 'all' || s.status === statusFilter;

      return matchesSearch && matchesStatus;
    });
  }, [sales, search, statusFilter]);

  return (
    <div className="space-y-5 animate-fade-in pb-12">
      
      {/* Header */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            {t('salesHistory.title')}
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            {t('salesHistory.subtitle')}
          </p>
        </div>
      </div>

      {/* Filters Bar */}
      <div className="bg-[#1e293b] p-4 rounded-xl border border-[#334155] flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t('salesHistory.searchPlaceholder')}
            className="w-full pl-9 pr-3 py-2 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-lg text-slate-100 placeholder-slate-400 focus:outline-none"
          />
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as any)}
          className="px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] focus:border-blue-500 rounded-lg text-slate-100 focus:outline-none cursor-pointer"
        >
          <option value="all">{t('salesHistory.allStatuses')}</option>
          <option value="payee">{t('salesHistory.paidStatus')}</option>
          <option value="partielle">{t('salesHistory.partialStatus')}</option>
          <option value="credit">{t('salesHistory.creditStatus')}</option>
        </select>
      </div>

      {/* Sales Table */}
      <div className="bg-[#1e293b] rounded-xl border border-[#334155] shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#0f172a] text-slate-300 font-bold border-b border-[#334155] uppercase tracking-wider text-[11px]">
                <th className="p-3.5">{t('salesHistory.thInvoiceDate')}</th>
                <th className="p-3.5">{t('salesHistory.thCustomer')}</th>
                <th className="p-3.5">{t('salesHistory.thItems')}</th>
                <th className="p-3.5 text-right">{t('salesHistory.thTotal')}</th>
                <th className="p-3.5 text-right">{t('salesHistory.thPaid')}</th>
                <th className="p-3.5 text-right">{t('salesHistory.thRemaining')}</th>
                <th className="p-3.5 text-center">{t('salesHistory.thStatus')}</th>
                <th className="p-3.5 text-center">{t('salesHistory.thActions')}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#334155] text-slate-200">
              {filteredSales.length === 0 ? (
                <tr>
                  <td colSpan={8} className="text-center p-8 text-slate-400">
                    {t('salesHistory.noSales')}
                  </td>
                </tr>
              ) : (
                filteredSales.map((sale) => (
                  <tr key={sale.id} className="hover:bg-[#0f172a]/50 transition-colors">
                    <td className="p-3.5 font-bold text-slate-100">
                      <div dir="ltr" className="font-mono">{sale.invoiceNumber}</div>
                      <div className="text-[10px] text-slate-400 font-normal" dir="ltr">
                        {new Date(sale.date).toLocaleDateString()} {new Date(sale.date).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </div>
                    </td>

                    <td className="p-3.5 font-semibold text-slate-200">
                      {sale.customerName}
                    </td>

                    <td className="p-3.5 text-slate-400">
                      <span dir="ltr" className="font-mono">{sale.items.length}</span> ({sale.items.map((i) => i.partName).slice(0, 1).join(', ')}...)
                    </td>

                    <td className="p-3.5 text-right font-extrabold text-slate-100">
                      <span dir="ltr" className="inline-block font-mono">
                        {formatDA(sale.totalAmount, settings.currencySymbol)}
                      </span>
                    </td>

                    <td className="p-3.5 text-right text-emerald-400 font-bold">
                      <span dir="ltr" className="inline-block font-mono">
                        {formatDA(sale.paidAmount, settings.currencySymbol)}
                      </span>
                    </td>

                    <td className="p-3.5 text-right font-bold text-red-400">
                      {sale.dueAmount > 0 ? (
                        <span dir="ltr" className="inline-block font-mono">
                          {formatDA(sale.dueAmount, settings.currencySymbol)}
                        </span>
                      ) : '-'}
                    </td>

                    <td className="p-3.5 text-center">
                      <span
                        className={`text-[10px] font-extrabold px-2 py-0.5 rounded uppercase ${
                          sale.status === 'payee'
                            ? 'bg-emerald-500/20 text-emerald-300'
                            : sale.status === 'partielle'
                            ? 'bg-amber-500/20 text-amber-300'
                            : 'bg-red-500/20 text-red-300'
                        }`}
                      >
                        {sale.status === 'payee' ? t('salesHistory.paidStatus') : sale.status === 'partielle' ? t('salesHistory.partialStatus') : t('salesHistory.creditStatus')}
                      </span>
                    </td>

                    <td className="p-3.5 text-center">
                      <div className="flex items-center justify-center gap-1">
                        <button
                          onClick={() => generateInvoicePDF(sale, settings)}
                          className="p-1.5 hover:bg-blue-500/10 text-blue-400 rounded-lg transition-colors cursor-pointer"
                          title={t('salesHistory.printInvoice')}
                        >
                          <FileText className="w-4 h-4" />
                        </button>

                        {sale.dueAmount > 0 && (
                          <button
                            onClick={() => {
                              const extra = prompt(`Paiement de dette pour ${sale.invoiceNumber} (Reste: ${sale.dueAmount} ${settings.currencySymbol}). Entrez le montant versé:`);
                              if (extra && Number(extra) > 0) {
                                onSettleDebt(sale.id, Number(extra));
                              }
                            }}
                            className="p-1.5 hover:bg-emerald-500/10 text-emerald-400 rounded-lg transition-colors cursor-pointer"
                            title={t('salesHistory.settleDebt')}
                          >
                            <CheckCircle2 className="w-4 h-4" />
                          </button>
                        )}

                        <button
                          onClick={() => setSelectedSaleDetail(sale)}
                          className="p-1.5 hover:bg-blue-500/10 text-blue-400 rounded-lg transition-colors cursor-pointer"
                          title={t('salesHistory.viewDetails')}
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Sale Detail Modal */}
      {selectedSaleDetail && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
          <div className="bg-[#1e293b] border border-[#334155] rounded-xl max-w-lg w-full p-6 space-y-4 text-slate-100">
            <div className="flex items-center justify-between pb-3 border-b border-[#334155]">
              <div>
                <h3 className="font-bold text-base text-slate-100 flex items-center gap-2">
                  <span>{t('salesHistory.viewDetails')}</span>
                  <span dir="ltr" className="font-mono">{selectedSaleDetail.invoiceNumber}</span>
                </h3>
                <p className="text-xs text-slate-400">{t('salesHistory.thCustomer')}: {selectedSaleDetail.customerName}</p>
              </div>
              <button
                onClick={() => setSelectedSaleDetail(null)}
                className="text-slate-400 hover:text-slate-200 font-bold cursor-pointer"
              >
                ✕
              </button>
            </div>

            <div className="space-y-2 max-h-60 overflow-y-auto">
              {selectedSaleDetail.items.map((item, idx) => (
                <div key={idx} className="p-2.5 bg-[#0f172a] rounded-lg border border-[#334155] flex items-center justify-between text-xs">
                  <div>
                    <div className="font-bold text-slate-100">{item.partName}</div>
                    <div className="text-[10px] text-slate-400">
                      OEM: <span dir="ltr">{item.referenceOEM}</span> | {t('common.qty')}: <span dir="ltr" className="font-mono">{item.quantity}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="font-extrabold text-slate-100">
                      <span dir="ltr" className="font-mono">
                        {formatDA(item.totalPrice, settings.currencySymbol)}
                      </span>
                    </div>
                    <button
                      onClick={() => {
                        const qtyStr = prompt(`Quantité à retourner pour ${item.partName} (Max: ${item.quantity}):`, '1');
                        if (!qtyStr) return;
                        const qty = parseInt(qtyStr, 10);
                        if (isNaN(qty) || qty <= 0 || qty > item.quantity) {
                          alert('Quantité invalide.');
                          return;
                        }
                        const reason = prompt('Motif du retour (ex: Pièce défectueuse, Erreur de commande):', 'Retour client') || 'Retour client';
                        onProcessReturn(selectedSaleDetail, item.partId, qty, reason);
                      }}
                      className="px-2 py-1 bg-amber-500/10 hover:bg-amber-500/20 text-amber-400 border border-amber-500/30 rounded flex items-center gap-1 text-[11px] font-medium transition-colors cursor-pointer"
                      title={t('salesHistory.processReturn')}
                    >
                      <RotateCcw className="w-3 h-3" />
                      <span>{t('salesHistory.processReturn')}</span>
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="pt-3 border-t border-[#334155] flex justify-end gap-2">
              <button
                onClick={() => {
                  generateInvoicePDF(selectedSaleDetail, settings);
                  setSelectedSaleDetail(null);
                }}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg font-bold text-xs cursor-pointer flex items-center gap-1.5"
              >
                <FileText className="w-3.5 h-3.5" />
                <span>{t('salesHistory.printInvoice')}</span>
              </button>
              <button
                onClick={() => setSelectedSaleDetail(null)}
                className="px-4 py-2 bg-[#0f172a] border border-[#334155] text-slate-300 rounded-lg font-bold text-xs hover:bg-[#334155] cursor-pointer"
              >
                {t('common.close')}
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
