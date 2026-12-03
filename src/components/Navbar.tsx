import {
  AlertTriangle,
  Camera,
  Database,
  Globe,
  LogOut,
  Moon,
  Search,
  Sun,
  Wallet
} from 'lucide-react';
import React, { useState } from 'react';
import { AutoPart, StoreSettings, User } from '../types';
import { CameraBarcodeScannerModal } from './Common/CameraBarcodeScannerModal';
import { SaaSStore, getSubscriptionBadgeInfo } from '../lib/firebase';
import { useLanguage, Language } from '../context/LanguageContext';
import { formatDA } from '../lib/format';

interface NavbarProps {
  currentUser: User;
  settings: StoreSettings;
  darkMode: boolean;
  setDarkMode: (val: boolean) => void;
  onOpenAuthModal: () => void;
  onOpenSettingsModal: () => void;
  lowStockCount: number;
  cashBalance: number;
  searchQuery: string;
  setSearchQuery: (q: string) => void;
  onNavigateToStock: () => void;
  parts?: AutoPart[];
  onLogout?: () => void;
  currentStore?: SaaSStore | null;
  isSuperAdmin?: boolean;
  onOpenSuperAdmin?: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  currentUser,
  settings,
  darkMode,
  setDarkMode,
  onOpenAuthModal,
  onOpenSettingsModal,
  lowStockCount,
  cashBalance,
  searchQuery,
  setSearchQuery,
  onNavigateToStock,
  parts = [],
  onLogout,
  currentStore,
  isSuperAdmin,
  onOpenSuperAdmin,
}) => {
  const [isCameraOpen, setIsCameraOpen] = useState(false);
  const { language, setLanguage, t, isRTL } = useLanguage();

  const handleCycleLanguage = () => {
    if (language === 'ar') setLanguage('fr');
    else if (language === 'fr') setLanguage('en');
    else setLanguage('ar');
  };

  return (
    <header className="sticky top-0 z-30 bg-[#0f172a] border-b border-[#334155] h-16 transition-colors duration-200">
      <div className="px-4 sm:px-6 h-full flex items-center justify-between gap-4">
        
        {/* Search Bar - Global Part / OEM Reference / Barcode Search */}
        <div className="flex-1 max-w-md relative flex items-center gap-2">
          <div className="relative flex-1">
            <Search className={`absolute ${isRTL ? 'right-3' : 'left-3'} top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400`} />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  onNavigateToStock();
                }
              }}
              placeholder={t('navbar.searchPlaceholder')}
              className={`w-full ${isRTL ? 'pr-9 pl-16' : 'pl-9 pr-16'} py-2 text-xs bg-[#1e293b] border border-[#334155] rounded-lg text-slate-100 placeholder-slate-400 focus:outline-none focus:border-blue-500 transition-all`}
            />
            <span className={`absolute ${isRTL ? 'left-2' : 'right-2'} top-1/2 -translate-y-1/2 text-[9px] font-extrabold tracking-wider text-slate-400 bg-[#334155] px-1.5 py-0.5 rounded`}>
              {t('navbar.enterKey')}
            </span>
          </div>
          <button
            type="button"
            onClick={() => setIsCameraOpen(true)}
            className="p-2 bg-blue-600/20 hover:bg-blue-600 text-blue-400 hover:text-white border border-blue-500/30 rounded-lg transition-colors flex items-center gap-1.5 cursor-pointer"
            title={t('navbar.camera')}
          >
            <Camera className="w-4 h-4" />
            <span className="text-xs font-bold hidden sm:inline">{t('navbar.camera')}</span>
          </button>
        </div>

        {/* Camera Barcode Scanner Modal */}
        <CameraBarcodeScannerModal
          isOpen={isCameraOpen}
          onClose={() => setIsCameraOpen(false)}
          parts={parts}
          onScanSuccess={(barcodeText) => {
            setSearchQuery(barcodeText);
            onNavigateToStock();
            setIsCameraOpen(false);
          }}
          title={t('navbar.camera')}
        />

        {/* Right Section Actions & Profile */}
        <div className="flex items-center gap-2 sm:gap-3">
          
          {/* Language Switcher (FR | ع | EN) */}
          <div className="flex items-center bg-[#1e293b] rounded-lg p-0.5 border border-[#334155]">
            <button
              type="button"
              onClick={() => setLanguage('ar')}
              className={`px-2 py-1 text-xs font-black rounded-md transition-all cursor-pointer ${
                language === 'ar'
                  ? 'bg-blue-600 text-white shadow'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
              title="العربية (Arabic)"
            >
              ع
            </button>
            <button
              type="button"
              onClick={() => setLanguage('fr')}
              className={`px-2 py-1 text-xs font-black rounded-md transition-all cursor-pointer ${
                language === 'fr'
                  ? 'bg-blue-600 text-white shadow'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
              title="Français"
            >
              FR
            </button>
            <button
              type="button"
              onClick={() => setLanguage('en')}
              className={`px-2 py-1 text-xs font-black rounded-md transition-all cursor-pointer ${
                language === 'en'
                  ? 'bg-blue-600 text-white shadow'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
              title="English"
            >
              EN
            </button>
          </div>

          {/* Low Stock Alert Button */}
          <button
            onClick={onNavigateToStock}
            className={`relative flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded-lg text-xs font-semibold transition-all border cursor-pointer ${
              lowStockCount > 0
                ? 'bg-amber-500/10 text-amber-400 border-amber-500/20 hover:bg-amber-500/20'
                : 'bg-[#1e293b] text-slate-300 border-[#334155]'
            }`}
            title={t('navbar.alerts')}
          >
            <AlertTriangle className={`w-3.5 h-3.5 ${lowStockCount > 0 ? 'text-amber-400 animate-pulse' : ''}`} />
            <span className="hidden md:inline">{t('navbar.alerts')}:</span>
            <span className="font-bold px-1.5 py-0.5 bg-amber-500/20 rounded text-amber-300">
              {lowStockCount}
            </span>
          </button>

          {/* Cash Register Balance Widget */}
          <div className="hidden lg:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#1e293b] border border-[#334155] text-emerald-400 text-xs font-semibold">
            <Wallet className="w-3.5 h-3.5 text-emerald-400" />
            <span className="text-slate-400">{t('navbar.cash')}:</span>
            <span className="font-bold text-slate-100">
              <span dir="ltr" className="inline-block font-mono">
                {formatDA(cashBalance, settings.currencySymbol)}
              </span>
            </span>
          </div>

          {/* Backup & Settings Trigger */}
          <button
            onClick={onOpenSettingsModal}
            className="flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 text-xs font-semibold bg-[#1e293b] hover:bg-[#334155] text-slate-200 rounded-lg transition-colors border border-[#334155] cursor-pointer"
            title={t('navbar.baseSync')}
          >
            <Database className="w-3.5 h-3.5 text-blue-400" />
            <span className="hidden xl:inline">{t('navbar.baseSync')}</span>
          </button>

          {/* Dark / Light Toggle */}
          <button
            onClick={() => setDarkMode(!darkMode)}
            className="p-2 text-slate-300 hover:text-white rounded-lg hover:bg-[#1e293b] transition-colors cursor-pointer"
            title={darkMode ? t('navbar.lightMode') : t('navbar.darkMode')}
          >
            {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-300" />}
          </button>

          {/* Super Admin HQ button */}
          {isSuperAdmin && onOpenSuperAdmin && (
            <button
              onClick={onOpenSuperAdmin}
              className="px-3 py-1.5 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white rounded-xl text-xs font-bold shadow-md transition-all flex items-center gap-1.5 cursor-pointer"
              title={t('navbar.superAdmin')}
            >
              <span>👑</span>
              <span className="hidden sm:inline">{t('navbar.superAdmin')}</span>
            </button>
          )}

          {/* SaaS Subscription badge */}
          {currentStore && (
            <div
              className={`hidden md:flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold ${getSubscriptionBadgeInfo(currentStore).badgeClass}`}
              title={t('navbar.subscription')}
            >
              <span>{t('navbar.subscription')}:</span>
              <span>{getSubscriptionBadgeInfo(currentStore).label}</span>
            </div>
          )}

          {/* User Profile / Switch Role */}
          <div className="h-6 w-px bg-[#334155]" />

          <div className="flex items-center gap-2">
            <button
              onClick={onOpenAuthModal}
              className="flex items-center gap-2 pl-1 pr-2 py-1 rounded-lg hover:bg-[#1e293b] transition-colors text-left cursor-pointer"
              title={t('navbar.profile')}
            >
              <img
                src={currentUser.avatar || 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150'}
                alt={currentUser.name}
                className="w-8 h-8 rounded-full object-cover border border-[#334155]"
              />
              <div className="hidden sm:block">
                <div className="text-xs font-bold text-slate-100 leading-tight">
                  {currentUser.name}
                </div>
                <div className="text-[10px] uppercase font-semibold text-cyan-400">
                  {isSuperAdmin ? 'Super Admin' : currentUser.role === 'admin' ? t('nav.admin') || 'Admin' : t('nav.pos') || 'Vendeur'}
                </div>
              </div>
            </button>

            {/* Dedicated Logout button */}
            <button
              onClick={() => {
                if (onLogout) {
                  onLogout();
                } else {
                  onOpenAuthModal();
                }
              }}
              className="p-2 bg-red-600/15 hover:bg-red-600 text-red-400 hover:text-white rounded-lg border border-red-500/30 transition-all flex items-center justify-center cursor-pointer"
              title={t('navbar.logout')}
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>

        </div>

      </div>
    </header>
  );
};
