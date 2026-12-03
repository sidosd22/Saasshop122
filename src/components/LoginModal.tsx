import { CheckCircle2, Shield, UserCheck, X, Store, Mail, User as UserIcon, LogOut } from 'lucide-react';
import React, { useState } from 'react';
import { User, UserRole } from '../types';
import { SaaSStore } from '../lib/firebase';

interface LoginModalProps {
  isOpen: boolean;
  onClose: () => void;
  currentUser: User;
  users?: User[];
  currentStore?: SaaSStore | null;
  onSelectUser?: (user: User) => void;
  onSelectRole?: (role: UserRole) => void;
  onLogout?: () => void;
}

export const LoginModal: React.FC<LoginModalProps> = ({
  isOpen,
  onClose,
  currentUser,
  currentStore,
  onSelectRole,
  onLogout,
}) => {
  const [loadingRole, setLoadingRole] = useState<boolean>(false);

  if (!isOpen) return null;

  const currentRole = currentUser.role || currentStore?.role || 'admin';
  const ownerName =
    (currentUser.name && currentUser.name !== 'Gérant Principal'
      ? currentUser.name
      : currentStore?.ownerName) ||
    currentUser.name ||
    'Gérant Principal';
  const email = currentUser.email || currentStore?.email || 'contact@garagemanager.dz';
  const storeName = currentStore?.storeName || 'Garage El Bahdja - Pièces Auto';

  const handleRoleChange = async (newRole: UserRole) => {
    if (newRole === currentRole) return;
    setLoadingRole(true);
    try {
      if (onSelectRole) {
        await onSelectRole(newRole);
      }
    } finally {
      setLoadingRole(false);
      onClose();
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/80 backdrop-blur-sm animate-fade-in">
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl max-w-md w-full overflow-hidden">
        
        {/* Modal Header */}
        <div className="p-5 bg-gradient-to-r from-slate-900 to-cyan-950 text-white flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-cyan-500/20 rounded-xl text-cyan-400">
              <Shield className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-base">Compte Firebase & Accès</h3>
              <p className="text-xs text-slate-300">Synchronisé avec votre boutique Firestore</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 hover:bg-white/10 rounded-lg text-slate-300 hover:text-white transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 space-y-5">
          
          {/* Current Firebase Account Card */}
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/80 space-y-3">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-full bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-600 dark:text-cyan-400 font-bold text-lg">
                {ownerName.charAt(0).toUpperCase()}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between gap-2">
                  <h4 className="font-bold text-sm text-slate-900 dark:text-slate-100 truncate">
                    {ownerName}
                  </h4>
                  <span
                    className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase ${
                      currentRole === 'admin'
                        ? 'bg-purple-500/20 text-purple-600 dark:text-purple-300'
                        : 'bg-emerald-500/20 text-emerald-600 dark:text-emerald-300'
                    }`}
                  >
                    {currentRole === 'admin' ? 'Administrateur' : 'Vendeur / Caisse'}
                  </span>
                </div>
                <div className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400 truncate mt-0.5">
                  <Mail className="w-3.5 h-3.5 flex-shrink-0" />
                  <span className="truncate">{email}</span>
                </div>
                <div className="flex items-center gap-1.5 text-xs text-cyan-600 dark:text-cyan-400 truncate mt-1 font-medium">
                  <Store className="w-3.5 h-3.5 flex-shrink-0" />
                  <span className="truncate">{storeName}</span>
                </div>
              </div>
            </div>

            <div className="pt-2 border-t border-slate-200 dark:border-slate-700/60 flex items-center justify-between text-[11px] text-slate-500">
              <span>Statut de l'abonnement :</span>
              <span className="font-bold text-emerald-600 dark:text-emerald-400">
                ● Actif ({currentStore?.plan || 'Standard'})
              </span>
            </div>
          </div>

          {/* Role selection in the garage */}
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Changer le rôle de session (Garage)
            </label>

            <div className="grid grid-cols-1 gap-2">
              <button
                type="button"
                onClick={() => handleRoleChange('admin')}
                disabled={loadingRole}
                className={`w-full flex items-center justify-between p-3 rounded-xl border transition-all text-left ${
                  currentRole === 'admin'
                    ? 'bg-purple-500/10 border-purple-500 text-slate-900 dark:text-white ring-2 ring-purple-500/30'
                    : 'bg-slate-50 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700 hover:border-slate-400 dark:hover:border-slate-600'
                }`}
              >
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-purple-500/15 text-purple-600 dark:text-purple-400">
                    <UserCheck className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="font-bold text-sm">Administrateur</div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">
                      Accès complet : prix d'achat, bilans, stock & paramètres
                    </div>
                  </div>
                </div>
                {currentRole === 'admin' && (
                  <CheckCircle2 className="w-5 h-5 text-purple-600 dark:text-purple-400 flex-shrink-0" />
                )}
              </button>

              <button
                type="button"
                onClick={() => handleRoleChange('vendeur')}
                disabled={loadingRole}
                className={`w-full flex items-center justify-between p-3 rounded-xl border transition-all text-left ${
                  currentRole === 'vendeur' || currentRole === 'employee'
                    ? 'bg-emerald-500/10 border-emerald-500 text-slate-900 dark:text-white ring-2 ring-emerald-500/30'
                    : 'bg-slate-50 dark:bg-slate-800/50 border-slate-200 dark:border-slate-700 hover:border-slate-400 dark:hover:border-slate-600'
                }`}
              >
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                    <UserIcon className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="font-bold text-sm">Vendeur / Comptoir</div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">
                      Caisse POS, consultation stock, ventes comptoir et clients
                    </div>
                  </div>
                </div>
                {(currentRole === 'vendeur' || currentRole === 'employee') && (
                  <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400 flex-shrink-0" />
                )}
              </button>
            </div>
          </div>

          {/* Modal Footer */}
          <div className="pt-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between">
            {onLogout && (
              <button
                onClick={() => {
                  onLogout();
                  onClose();
                }}
                className="flex items-center gap-1.5 px-3 py-2 bg-red-600/15 hover:bg-red-600 text-red-500 hover:text-white border border-red-500/30 rounded-xl text-xs font-bold transition-all"
              >
                <LogOut className="w-4 h-4" />
                <span>Déconnexion (Firebase)</span>
              </button>
            )}

            <button
              onClick={onClose}
              className="px-4 py-2 bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 rounded-xl text-xs font-bold hover:opacity-90 transition-opacity ml-auto"
            >
              Fermer
            </button>
          </div>

        </div>

      </div>
    </div>
  );
};

