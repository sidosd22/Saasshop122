import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  Boxes,
  CircleDollarSign,
  PackageCheck,
  Plus,
  Receipt,
  ShoppingCart,
  TrendingUp,
  Users,
  Wallet
} from 'lucide-react';
import React, { useMemo, useState } from 'react';
import { AutoPart, Customer, Purchase, Sale, StoreSettings } from '../types';
import { useLanguage } from '../context/LanguageContext';
import { formatDA } from '../lib/format';

interface DashboardProps {
  parts: AutoPart[];
  sales: Sale[];
  purchases: Purchase[];
  customers: Customer[];
  cashBalance: number;
  settings: StoreSettings;
  onNavigateTab: (tab: any) => void;
  onOpenAddPartModal: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({
  parts,
  sales,
  purchases,
  customers,
  cashBalance,
  settings,
  onNavigateTab,
  onOpenAddPartModal,
}) => {
  const { t } = useLanguage();
  const [timePeriod, setTimePeriod] = useState<'jour' | 'semaine' | 'mois'>('mois');

  // Filter sales & purchases by selected time period
  const filteredSales = useMemo(() => {
    const now = new Date();
    return sales.filter((s) => {
      const saleDate = new Date(s.date);
      if (timePeriod === 'jour') {
        return saleDate.toDateString() === now.toDateString();
      } else if (timePeriod === 'semaine') {
        const oneWeekAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
        return saleDate >= oneWeekAgo;
      } else {
        return saleDate.getMonth() === now.getMonth() && saleDate.getFullYear() === now.getFullYear();
      }
    });
  }, [sales, timePeriod]);

  // Calculations
  const totalSalesRevenue = useMemo(() => {
    return filteredSales.reduce((sum, s) => sum + s.totalAmount, 0);
  }, [filteredSales]);

  const totalPurchasesCost = useMemo(() => {
    const now = new Date();
    const periodPurchases = purchases.filter((p) => {
      const pDate = new Date(p.date);
      if (timePeriod === 'jour') {
        return pDate.toDateString() === now.toDateString();
      } else if (timePeriod === 'semaine') {
        const oneWeekAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
        return pDate >= oneWeekAgo;
      } else {
        return pDate.getMonth() === now.getMonth() && pDate.getFullYear() === now.getFullYear();
      }
    });
    return periodPurchases.reduce((sum, p) => sum + p.totalAmount, 0);
  }, [purchases, timePeriod]);

  // Estimated gross profit (Marge brute)
  const estimatedProfit = useMemo(() => {
    return filteredSales.reduce((sum, sale) => {
      const saleProfit = sale.items.reduce((itemSum, item) => {
        const profitPerUnit = item.unitPrice - item.purchasePrice;
        return itemSum + profitPerUnit * item.quantity;
      }, 0);
      return sum + saleProfit - (sale.discountTotal || 0);
    }, 0);
  }, [filteredSales]);

  // Low stock items count
  const lowStockParts = useMemo(() => {
    return parts.filter((p) => p.stockQuantity <= p.minStockAlert);
  }, [parts]);

  // Total Customer Debts (Créances clients)
  const totalCustomerDebts = useMemo(() => {
    return customers.reduce((sum, c) => sum + (c.debt || 0), 0);
  }, [customers]);

  // Top Selling Products
  const topSellingParts = useMemo(() => {
    const partSalesMap = new Map<string, { part: AutoPart; totalQty: number; totalRevenue: number }>();

    sales.forEach((s) => {
      s.items.forEach((item) => {
        const existingPart = parts.find((p) => p.id === item.partId);
        if (existingPart) {
          const current = partSalesMap.get(item.partId) || {
            part: existingPart,
            totalQty: 0,
            totalRevenue: 0,
          };
          current.totalQty += item.quantity;
          current.totalRevenue += item.totalPrice;
          partSalesMap.set(item.partId, current);
        }
      });
    });

    return Array.from(partSalesMap.values())
      .sort((a, b) => b.totalQty - a.totalQty)
      .slice(0, 5);
  }, [sales, parts]);

  return (
    <div className="space-y-6 animate-fade-in pb-12">
      
      {/* Top Header & Period Selector */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-[#1e293b] p-6 rounded-xl border border-[#334155]">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            {t('dashboard.title')}
            <span className="text-[10px] px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20 font-extrabold uppercase tracking-wider">
              DZ-Auto Pro
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            {t('dashboard.subtitle')}
          </p>
        </div>

        {/* Time Period Filter Tabs */}
        <div className="flex items-center gap-1 bg-[#0f172a] p-1 rounded-lg border border-[#334155]">
          {(['jour', 'semaine', 'mois'] as const).map((period) => {
            const periodLabelKey =
              period === 'jour'
                ? 'period.today'
                : period === 'semaine'
                ? 'period.week'
                : 'period.month';

            return (
              <button
                key={period}
                onClick={() => setTimePeriod(period)}
                className={`px-3 py-1.5 rounded text-xs font-bold capitalize transition-all cursor-pointer ${
                  timePeriod === period
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {t(periodLabelKey)}
              </button>
            );
          })}
        </div>
      </div>

      {/* KPI Stats Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        
        {/* Sales Card */}
        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155]">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              {t('dashboard.revenue')}
            </span>
            <div className="p-2 bg-emerald-500/10 text-emerald-400 rounded-lg">
              <ShoppingCart className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-slate-100 tracking-tight">
            <span dir="ltr" className="inline-block font-mono">
              {formatDA(totalSalesRevenue, settings.currencySymbol)}
            </span>
          </div>
          <div className="flex items-center gap-1 mt-2 text-xs text-emerald-400 font-semibold">
            <ArrowUpRight className="w-3.5 h-3.5" />
            <span>
              <span dir="ltr" className="inline-block font-mono mr-1 ml-1">{filteredSales.length}</span> {t('dashboard.registeredInvoices')}
            </span>
          </div>
        </div>

        {/* Estimated Profit Card */}
        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155]">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              {t('dashboard.grossMargin')}
            </span>
            <div className="p-2 bg-blue-500/10 text-blue-400 rounded-lg">
              <TrendingUp className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-blue-400 tracking-tight">
            <span dir="ltr" className="inline-block font-mono">
              {formatDA(estimatedProfit, settings.currencySymbol)}
            </span>
          </div>
          <div className="flex items-center gap-1 mt-2 text-xs text-slate-400">
            <span>{t('dashboard.estimatedProfit')}</span>
          </div>
        </div>

        {/* Low Stock Alert Card */}
        <div
          onClick={() => onNavigateTab('stock')}
          className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] cursor-pointer hover:border-amber-500/50 transition-all group"
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              {t('dashboard.lowStockAlerts')}
            </span>
            <div className="p-2 bg-amber-500/10 text-amber-400 rounded-lg group-hover:scale-110 transition-transform">
              <AlertTriangle className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-amber-400 tracking-tight">
            <span dir="ltr" className="inline-block font-mono mr-1 ml-1">{lowStockParts.length}</span>
            <span className="text-xs font-normal text-slate-400">{t('dashboard.references')}</span>
          </div>
          <div className="flex items-center gap-1 mt-2 text-xs text-amber-400 font-semibold">
            <span>{t('dashboard.viewLowStock')} →</span>
          </div>
        </div>

        {/* Customer Debts Card */}
        <div
          onClick={() => onNavigateTab('customers')}
          className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] cursor-pointer hover:border-red-500/50 transition-all group"
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              {t('dashboard.customerDebts')}
            </span>
            <div className="p-2 bg-red-500/10 text-red-400 rounded-lg group-hover:scale-110 transition-transform">
              <Users className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-black text-red-400 tracking-tight">
            <span dir="ltr" className="inline-block font-mono">
              {formatDA(totalCustomerDebts, settings.currencySymbol)}
            </span>
          </div>
          <div className="flex items-center gap-1 mt-2 text-xs text-red-400 font-semibold">
            <span>{t('dashboard.manageCustomerCredits')} →</span>
          </div>
        </div>

      </div>

      {/* Quick Actions Shortcuts Bar */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="font-bold text-sm text-slate-100">{t('dashboard.quickActions')}</h3>
          <p className="text-xs text-slate-400">{t('dashboard.quickActionsSub')}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => onNavigateTab('pos')}
            className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg font-bold text-xs shadow-md transition-all active:scale-95 cursor-pointer"
          >
            <ShoppingCart className="w-4 h-4" />
            <span>{t('dashboard.newSale')}</span>
          </button>

          <button
            onClick={onOpenAddPartModal}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg font-bold text-xs shadow-md transition-all active:scale-95 cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>{t('dashboard.addPart')}</span>
          </button>

          <button
            onClick={() => onNavigateTab('cash')}
            className="flex items-center gap-2 px-4 py-2 bg-[#0f172a] hover:bg-[#334155] text-slate-200 rounded-lg font-bold text-xs border border-[#334155] transition-all cursor-pointer"
          >
            <Wallet className="w-4 h-4 text-blue-400" />
            <span>{t('dashboard.cashManagement')}</span>
          </button>
        </div>
      </div>

      {/* Main Grid: Top Selling Parts & Low Stock Table */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Top Selling Auto Parts */}
        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#334155]">
            <div>
              <h3 className="font-bold text-sm text-slate-100">
                {t('dashboard.topSellingTitle')}
              </h3>
              <p className="text-xs text-slate-400">{t('dashboard.topSellingSub')}</p>
            </div>
            <BarChart3 className="w-5 h-5 text-blue-400" />
          </div>

          <div className="space-y-3 flex-1">
            {topSellingParts.length === 0 ? (
              <p className="text-xs text-slate-500 italic p-4 text-center">{t('dashboard.noSalesData')}</p>
            ) : (
              topSellingParts.map(({ part, totalQty, totalRevenue }, index) => (
                <div
                  key={part.id}
                  className="p-3 bg-[#0f172a] rounded-lg flex items-center justify-between gap-3 border border-[#334155]"
                >
                  <div className="flex items-center gap-3">
                    <span className="w-6 h-6 rounded bg-blue-500/10 text-blue-400 font-extrabold text-xs flex items-center justify-center font-mono" dir="ltr">
                      #{index + 1}
                    </span>
                    <div>
                      <div className="font-bold text-xs text-slate-100">
                        {part.name}
                      </div>
                      <div className="text-[11px] text-slate-400">
                        OEM: <code className="text-blue-400 font-mono" dir="ltr">{part.referenceOEM}</code>
                      </div>
                    </div>
                  </div>

                  <div className="text-right">
                    <div className="font-bold text-xs text-emerald-400">
                      <span dir="ltr" className="inline-block font-mono mr-1 ml-1">{totalQty}</span> {part.unit}s
                    </div>
                    <div className="text-[10px] text-slate-400">
                      <span dir="ltr" className="inline-block font-mono">
                        {formatDA(totalRevenue, settings.currencySymbol)}
                      </span>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Low Stock Alerts Table */}
        <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#334155]">
            <div>
              <h3 className="font-bold text-sm text-slate-100 flex items-center gap-2">
                {t('dashboard.criticalStock')}
                {lowStockParts.length > 0 && (
                  <span className="text-[10px] bg-red-500 text-white font-extrabold px-2 py-0.5 rounded-full font-mono" dir="ltr">
                    {lowStockParts.length}
                  </span>
                )}
              </h3>
              <p className="text-xs text-slate-400">{t('dashboard.criticalStockSub')}</p>
            </div>
            <AlertTriangle className="w-5 h-5 text-amber-400" />
          </div>

          <div className="space-y-2 flex-1 overflow-y-auto max-h-80 pr-1">
            {lowStockParts.length === 0 ? (
              <div className="text-center p-8 text-xs text-slate-400">
                {t('dashboard.allStockHealthy')}
              </div>
            ) : (
              lowStockParts.map((part) => (
                <div
                  key={part.id}
                  className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg flex items-center justify-between gap-3"
                >
                  <div>
                    <div className="font-bold text-xs text-slate-100">
                      {part.name}
                    </div>
                    <div className="text-[11px] text-slate-400 flex items-center gap-2">
                      <span>OEM: <span dir="ltr" className="font-mono">{part.referenceOEM}</span></span>
                      <span>•</span>
                      <span>{t('dashboard.shelf')}: <span dir="ltr" className="font-mono">{part.locationShelf}</span></span>
                    </div>
                  </div>

                  <div className="text-right">
                    <span className="inline-block px-2 py-1 rounded bg-red-500/20 text-red-400 font-extrabold text-xs">
                      {t('dashboard.remaining')}: <span dir="ltr" className="font-mono inline-block">{part.stockQuantity}</span> / {t('dashboard.min')} <span dir="ltr" className="font-mono inline-block">{part.minStockAlert}</span>
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

      </div>

    </div>
  );
};
