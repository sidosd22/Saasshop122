import {
  ArrowDownUp,
  BarChart3,
  Barcode,
  Boxes,
  CreditCard,
  FileText,
  FolderTree,
  Gauge,
  Globe,
  LayoutDashboard,
  PackageCheck,
  Receipt,
  Settings,
  ShoppingCart,
  Store,
  Users,
  Wallet,
  Wrench
} from 'lucide-react';
import React from 'react';
import { UserRole, SUPPORTED_CURRENCIES, ActiveTab } from '../types';
import { useLanguage, TranslationKey } from '../context/LanguageContext';

interface SidebarProps {
  activeTab: ActiveTab;
  setActiveTab: (tab: ActiveTab) => void;
  userRole: UserRole;
  storeName: string;
  currencySymbol?: string;
  onCurrencyChange?: (currencyCode: string) => void;
  onOpenSettingsModal?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  setActiveTab,
  userRole,
  storeName,
  currencySymbol = 'DA',
  onCurrencyChange,
  onOpenSettingsModal,
}) => {
  const { t, isRTL, language } = useLanguage();

  const isTabAllowedForRole = (tab: ActiveTab, role: UserRole): boolean => {
    if (role === 'acheteur') {
      return tab === 'marketplace' || tab === 'mechanics';
    }

    if (role === 'admin' || role === 'super_admin' || role === 'Manager') {
      return true; // Full access for admins, super_admins, and managers
    }

    switch (tab) {
      case 'dashboard':
        return true;

      case 'pos':
        return role === 'Cashier' || role === 'Sales' || role === 'vendeur' || role === 'employee';

      case 'stock':
        return role === 'Stock Manager' || role === 'Sales' || role === 'vendeur' || role === 'Cashier' || role === 'employee';

      case 'categories':
        return role === 'Stock Manager';

      case 'sales':
        return role === 'Cashier' || role === 'Sales' || role === 'vendeur' || role === 'employee';

      case 'purchases':
        return false; // Hide purchase histories from general counter roles

      case 'customers':
        return role === 'Cashier' || role === 'Sales' || role === 'vendeur' || role === 'employee';

      case 'suppliers':
        return false; // Hide suppliers from counter roles & stock manager

      case 'cash':
        return role === 'Cashier';

      case 'movements':
        return role === 'Stock Manager';

      case 'barcodes':
        return role === 'Stock Manager' || role === 'Sales' || role === 'vendeur' || role === 'employee';

      case 'reports':
        return false; // Hide financial & profit stats from general counter roles

      case 'mechanics':
      case 'mechanic_dashboard':
        return true;

      default:
        return true;
    }
  };

  const navItems: {
    id: ActiveTab;
    translationKey: TranslationKey;
    icon: any;
    badgeKey?: TranslationKey;
    badgeColor?: string;
  }[] = [
    {
      id: 'dashboard',
      translationKey: 'sidebar.dashboard',
      icon: LayoutDashboard,
    },
    {
      id: 'pos',
      translationKey: 'sidebar.pos',
      icon: ShoppingCart,
      badgeKey: 'sidebar.badgeSale',
      badgeColor: 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30',
    },
    {
      id: 'stock',
      translationKey: 'sidebar.stock',
      icon: Boxes,
    },
    {
      id: 'marketplace',
      translationKey: 'sidebar.marketplace',
      icon: Globe,
      badgeKey: 'sidebar.badgeBourse',
      badgeColor: 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30',
    },
    {
      id: 'mechanic_dashboard',
      translationKey: 'sidebar.mechanic_dashboard',
      icon: Gauge,
      badgeKey: 'sidebar.badgeWorkshop',
      badgeColor: 'bg-blue-500/20 text-blue-400 border border-blue-500/30',
    },
    {
      id: 'mechanics',
      translationKey: 'sidebar.mechanics',
      icon: Wrench,
    },
    {
      id: 'categories',
      translationKey: 'sidebar.categories',
      icon: FolderTree,
    },
    {
      id: 'sales',
      translationKey: 'sidebar.sales',
      icon: Receipt,
    },
    {
      id: 'purchases',
      translationKey: 'sidebar.purchases',
      icon: PackageCheck,
    },
    {
      id: 'customers',
      translationKey: 'sidebar.customers',
      icon: Users,
    },
    {
      id: 'suppliers',
      translationKey: 'sidebar.suppliers',
      icon: Store,
    },
    {
      id: 'cash',
      translationKey: 'sidebar.cash',
      icon: Wallet,
    },
    {
      id: 'movements',
      translationKey: 'sidebar.movements',
      icon: ArrowDownUp,
    },
    {
      id: 'barcodes',
      translationKey: 'sidebar.barcodes',
      icon: Barcode,
    },
    {
      id: 'reports',
      translationKey: 'sidebar.reports',
      icon: BarChart3,
    },
  ];

  const currentCurrencyCode =
    SUPPORTED_CURRENCIES.find(
      (c) =>
        c.symbol.toLowerCase() === currencySymbol.toLowerCase() ||
        c.code.toLowerCase() === currencySymbol.toLowerCase()
    )?.code || 'DZD';

  return (
    <aside className={`w-60 shrink-0 bg-[#1e293b] text-slate-300 min-h-screen flex flex-col ${isRTL ? 'border-l' : 'border-r'} border-[#334155] select-none`}>
      
      {/* Brand Header */}
      <div className="p-5 border-b border-[#334155] flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white font-extrabold text-sm shadow-md shadow-blue-500/20">
            DZ
          </div>
          <div>
            <div className="font-bold text-slate-100 text-sm tracking-tight leading-tight flex items-center gap-1.5">
              <span>Garage Manager</span>
              <span className="text-[9px] bg-blue-600 text-white font-extrabold px-1.5 py-0.5 rounded uppercase tracking-wider">
                DZ
              </span>
            </div>
            <p className="text-[10px] text-slate-400 font-medium">
              {language === 'ar' ? 'نظام قطع الغيار B2B' : language === 'en' ? 'B2B Auto Parts System' : 'Gestion Pièces Auto'}
            </p>
          </div>
        </div>
      </div>

      {/* Navigation Menu Links */}
      <nav className="flex-1 px-0 py-3 space-y-0.5 overflow-y-auto">
        <div className="px-5 pb-2 text-[10px] uppercase font-black tracking-wider text-slate-400">
          {t('sidebar.mainMenu')}
        </div>

        {navItems.map((item) => {
          if (!isTabAllowedForRole(item.id, userRole)) {
            return null;
          }

          const Icon = item.icon;
          const isActive = activeTab === item.id;

          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center justify-between px-5 py-2.5 text-xs font-semibold transition-all group cursor-pointer ${
                isActive
                  ? isRTL
                    ? 'bg-[#334155] text-blue-400 border-r-4 border-blue-500 font-bold'
                    : 'bg-[#334155] text-blue-400 border-l-4 border-blue-500 font-bold'
                  : 'text-slate-400 hover:text-slate-100 hover:bg-[#334155]/50 border-transparent'
              }`}
            >
              <div className="flex items-center gap-3">
                <Icon className={`w-4 h-4 transition-transform group-hover:scale-110 ${isActive ? 'text-blue-400' : 'text-slate-400 group-hover:text-blue-400'}`} />
                <span>{t(item.translationKey)}</span>
              </div>

              {item.badgeKey && (
                <span className={`text-[9px] px-1.5 py-0.5 rounded font-extrabold uppercase ${item.badgeColor}`}>
                  {t(item.badgeKey)}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Interactive Currency Switcher */}
      <div className="px-3 py-2 border-t border-[#334155]/50">
        <div className="bg-[#0f172a] border border-[#334155] rounded-xl p-2.5 flex flex-col gap-1.5 shadow-sm">
          <div className="flex items-center justify-between text-[11px] font-bold text-slate-300">
            <span className="flex items-center gap-1.5 text-cyan-400">
              <Globe className="w-3.5 h-3.5 text-cyan-400" />
              <span>{t('sidebar.currency')}</span>
            </span>
            <span className="text-[10px] bg-cyan-500/20 text-cyan-300 px-1.5 py-0.5 rounded font-mono font-extrabold">
              {currencySymbol}
            </span>
          </div>
          <select
            value={currentCurrencyCode}
            onChange={(e) => onCurrencyChange?.(e.target.value)}
            className="w-full bg-[#1e293b] text-slate-200 border border-[#334155] rounded-lg px-2 py-1 text-xs font-semibold focus:outline-none focus:ring-1 focus:ring-cyan-500 cursor-pointer"
            title="Changer la devise principale du magasin"
          >
            {SUPPORTED_CURRENCIES.map((c) => (
              <option key={c.code} value={c.code}>
                {c.symbol} - {language === 'ar' ? c.labelAr : c.labelFr}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Settings / Paramètres Quick Access Button */}
      {onOpenSettingsModal && (
        <div className="px-3 pt-1">
          <button
            type="button"
            onClick={onOpenSettingsModal}
            className="w-full flex items-center justify-between px-3.5 py-2 text-xs font-bold text-slate-200 hover:text-white bg-[#0f172a] hover:bg-[#334155] border border-[#334155] rounded-xl transition-all shadow-sm group cursor-pointer"
            title="Ouvrir les Paramètres du magasin"
          >
            <div className="flex items-center gap-2.5">
              <Settings className="w-4 h-4 text-cyan-400 transition-transform group-hover:rotate-90 duration-300" />
              <span>{t('sidebar.settings')}</span>
            </div>
            <span className="text-[9px] text-cyan-400 bg-cyan-500/10 border border-cyan-500/20 px-1.5 py-0.5 rounded font-mono">
              ⚙️
            </span>
          </button>
        </div>
      )}

      {/* User Role Footer Badge */}
      <div className="p-3 m-3 rounded-xl bg-[#0f172a] border border-[#334155] text-xs">
        <div className="text-[10px] text-slate-400">{t('sidebar.user')}</div>
        <div className="font-semibold text-slate-100 truncate mt-0.5">
          {storeName || 'Administrateur'}
        </div>
        <div className="text-[10px] text-emerald-400 font-medium flex items-center gap-1 mt-1">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
          <span>
            {userRole === 'admin' || userRole === 'super_admin'
              ? t('sidebar.connected')
              : `${userRole} • ${t('sidebar.online')}`}
          </span>
        </div>
      </div>

    </aside>
  );
};
