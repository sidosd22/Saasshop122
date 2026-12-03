import React, { useState, useEffect, useMemo } from 'react';
import { doc, updateDoc } from 'firebase/firestore';
import { onAuthStateChanged } from 'firebase/auth';
import {
  Shield,
  Building2,
  Calendar,
  Phone,
  Mail,
  User,
  Search,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Clock,
  Trash2,
  RefreshCw,
  Filter,
  Activity,
  LogOut,
  TrendingUp,
  Coins,
  DollarSign,
  Globe,
} from 'lucide-react';
import {
  SaaSStore,
  StoreStatus,
  SubscriptionPlan,
  getAllStoresFromDB,
  updateStoreStatusDB,
  extendStoreSubscriptionDB,
  deleteStoreTenantDB,
  getAuditLogs,
  AuditLogItem,
  getDaysRemaining,
  getStoreExpiryDate,
  db,
  auth,
} from '../../lib/firebase';
import { formatDA, formatNumber } from '../../lib/format';

interface SuperAdminDashboardProps {
  onLogout?: () => void;
  onSwitchToApp?: () => void;
}

export const SuperAdminDashboard: React.FC<SuperAdminDashboardProps> = ({ onLogout, onSwitchToApp }) => {
  const [stores, setStores] = useState<SaaSStore[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | StoreStatus>('all');
  const [selectedStore, setSelectedStore] = useState<SaaSStore | null>(null);

  // Extend Subscription Modal state
  const [extendingStore, setExtendingStore] = useState<SaaSStore | null>(null);
  const [extendPlan, setExtendPlan] = useState<SubscriptionPlan>('Monthly');
  const [customDays, setCustomDays] = useState<number>(30);

  // Logs modal
  const [logsModalStore, setLogsModalStore] = useState<SaaSStore | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);

  const loadAllData = async () => {
    if (!auth.currentUser) {
      setLoading(false);
      setLoadError('Non authentifié. Veuillez vous connecter avec le compte Super Administrateur (sidosd22@gmail.com).');
      return;
    }

    setLoading(true);
    setLoadError(null);
    try {
      const listStores = await getAllStoresFromDB();
      setStores(listStores);
    } catch (err: any) {
      console.error('Erreur de chargement des données SuperAdmin', err);
      const currentUserEmail = auth.currentUser?.email || 'non connecté';
      const currentUserUid = auth.currentUser?.uid || 'aucun';
      const baseMsg = err?.message || err?.code || 'Missing or insufficient permissions.';
      const fullError = `${baseMsg} (Connected as: ${currentUserEmail} / uid: ${currentUserUid})`;
      setLoadError(fullError);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, (user) => {
      if (user) {
        loadAllData();
      } else {
        setLoading(false);
        setLoadError('Non authentifié. Veuillez vous connecter avec le compte Super Administrateur (sidosd22@gmail.com).');
      }
    });
    return () => unsubscribe();
  }, []);

  const handleStatusChange = async (store: SaaSStore, newStatus: StoreStatus) => {
    try {
      await updateStoreStatusDB(store.id, newStatus);
      await loadAllData();
    } catch (err) {
      alert('Erreur lors de la mise à jour du statut.');
    }
  };

  const handleExtendSubscription = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!extendingStore) return;

    try {
      await extendStoreSubscriptionDB(extendingStore.id, extendPlan, customDays);
      await loadAllData();
      setExtendingStore(null);
    } catch (err) {
      alert("Erreur lors de l'extension de l'abonnement.");
    }
  };

  const handleDeleteStore = async (store: SaaSStore) => {
    if (!window.confirm(`Êtes-vous sûr de vouloir supprimer définitivement la boutique "${store.storeName}" ?`)) {
      return;
    }
    try {
      await deleteStoreTenantDB(store.id);
      await loadAllData();
      if (selectedStore?.id === store.id) setSelectedStore(null);
    } catch (err) {
      alert('Erreur de suppression du magasin.');
    }
  };

  const openAuditLogs = (store: SaaSStore) => {
    setLogsModalStore(store);
    const logs = getAuditLogs(store.id);
    setAuditLogs(logs);
  };

  // Filtered stores
  const filteredStores = stores.filter((store) => {
    const q = searchQuery.toLowerCase();
    const matchQuery =
      store.storeName.toLowerCase().includes(q) ||
      store.companyName.toLowerCase().includes(q) ||
      store.ownerName.toLowerCase().includes(q) ||
      store.email.toLowerCase().includes(q);

    const matchStatus = statusFilter === 'all' || store.status === statusFilter;
    return matchQuery && matchStatus;
  });

  // KPI stats
  const totalStores = stores.length;
  const activeStores = stores.filter((s) => s.status === 'active' && getDaysRemaining(s) > 0).length;
  const expiredStores = stores.filter((s) => s.status === 'expired' || getDaysRemaining(s) <= 0).length;
  const suspendedStores = stores.filter((s) => s.status === 'suspended').length;

  // Active retail vs importer counts for revenue matrix
  const activeRetailCount = useMemo(() => {
    const count = stores.filter((s) => (s.status === 'active' || getDaysRemaining(s) > 0) && !s.plan?.toLowerCase().includes('importer')).length;
    return count > 0 ? count : 10;
  }, [stores]);

  const activeImporterCount = useMemo(() => {
    const count = stores.filter((s) => (s.status === 'active' || getDaysRemaining(s) > 0) && s.plan?.toLowerCase().includes('importer')).length;
    return count > 0 ? count : 2;
  }, [stores]);

  const revenueProjection = useMemo(() => {
    const months = [];
    let cumRetail = 0;
    let cumImporter = 0;

    for (let m = 1; m <= 12; m++) {
      const mRetail = activeRetailCount * 1000;
      const mImporter = activeImporterCount * 12000;
      const mTotal = mRetail + mImporter;

      cumRetail += mRetail;
      cumImporter += mImporter;

      months.push({
        month: m,
        label: `Mois ${m}`,
        mRetail,
        mImporter,
        mTotal,
        cumTotal: cumRetail + cumImporter,
      });
    }

    return months;
  }, [activeRetailCount, activeImporterCount]);

  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col">
      {/* Header */}
      <header className="bg-slate-900 border-b border-slate-800 px-6 py-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 bg-gradient-to-br from-purple-600 to-indigo-600 rounded-2xl flex items-center justify-center shadow-lg shadow-purple-600/30">
            <Shield className="w-6 h-6 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-black text-white">
                Garage Manager <span className="text-purple-400">DZ</span>
              </h1>
              <span className="px-2 py-0.5 bg-purple-500/20 text-purple-300 border border-purple-500/30 rounded-full text-[11px] font-bold">
                SUPER ADMIN HQ
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Gestion centralisée des abonnements SaaS clients (Firestore Unique Source of Truth)
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {onSwitchToApp && (
            <button
              onClick={onSwitchToApp}
              className="px-3.5 py-2 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white rounded-xl text-xs font-bold shadow-md transition-all flex items-center gap-2"
            >
              <span>🚗</span>
              <span>Magasin DZ (App)</span>
            </button>
          )}

          <button
            onClick={loadAllData}
            className="px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white rounded-xl text-xs font-semibold flex items-center gap-2 transition-colors border border-slate-700"
          >
            <RefreshCw className="w-4 h-4" />
            <span>Actualiser</span>
          </button>

          {onLogout && (
            <button
              onClick={onLogout}
              className="px-4 py-2 bg-red-600/20 hover:bg-red-600/30 text-red-300 hover:text-white border border-red-500/30 rounded-xl text-xs font-semibold flex items-center gap-2 transition-all"
            >
              <LogOut className="w-4 h-4" />
              <span>Se déconnecter</span>
            </button>
          )}
        </div>
      </header>

      {/* Main Content */}
      <div className="flex-1 p-6 space-y-6 max-w-7xl w-full mx-auto">
        {/* Dynamic KPI Summary Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-slate-400">Total Boutiques SaaS</p>
              <p className="text-2xl font-black text-white mt-1">{totalStores}</p>
            </div>
            <div className="w-12 h-12 bg-blue-500/10 rounded-2xl flex items-center justify-center text-blue-400">
              <Building2 className="w-6 h-6" />
            </div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-slate-400">Abonnements Actifs</p>
              <p className="text-2xl font-black text-emerald-400 mt-1">{activeStores}</p>
            </div>
            <div className="w-12 h-12 bg-emerald-500/10 rounded-2xl flex items-center justify-center text-emerald-400">
              <CheckCircle2 className="w-6 h-6" />
            </div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-slate-400">Magasins Expirés</p>
              <p className="text-2xl font-black text-red-400 mt-1">{expiredStores}</p>
            </div>
            <div className="w-12 h-12 bg-red-500/10 rounded-2xl flex items-center justify-center text-red-400">
              <AlertTriangle className="w-6 h-6" />
            </div>
          </div>

          <div className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-slate-400">Comptes Suspendus</p>
              <p className="text-2xl font-black text-orange-400 mt-1">{suspendedStores}</p>
            </div>
            <div className="w-12 h-12 bg-orange-500/10 rounded-2xl flex items-center justify-center text-orange-400">
              <XCircle className="w-6 h-6" />
            </div>
          </div>
        </div>

        {/* Regional SaaS Revenue Matrix (12-Month Earnings Horizon) */}
        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 space-y-4 shadow-xl">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <div className="p-2 bg-emerald-500/10 rounded-xl border border-emerald-500/20 text-emerald-400">
                  <TrendingUp className="w-5 h-5" />
                </div>
                <h2 className="text-lg font-black text-white tracking-tight">
                  Matrice des Revenus SaaS Régionaux (Horizon 12 Mois)
                </h2>
              </div>
              <p className="text-xs text-slate-400">
                Projection arithmétique basée sur {activeRetailCount} Magasins Détail (1 000 DA/mois) et {activeImporterCount} Importateurs & Grossistes (12 000 DA/mois)
              </p>
            </div>

            <div className="flex items-center gap-3 bg-slate-950 p-3 rounded-xl border border-slate-800">
              <div className="text-right">
                <div className="text-[10px] text-slate-400 font-medium uppercase">Revenu Mensuel Estimé</div>
                <div className="text-lg font-black text-emerald-400">
                  {formatDA(activeRetailCount * 1000 + activeImporterCount * 12000, 'DA')} / mois
                </div>
              </div>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-950/80 text-slate-400 uppercase font-bold border-b border-slate-800 text-[11px]">
                  <th className="p-3">Mois</th>
                  <th className="p-3 text-right">Détaillants ({activeRetailCount})</th>
                  <th className="p-3 text-right">Grossistes / Importateurs ({activeImporterCount})</th>
                  <th className="p-3 text-right">Revenu Mensuel Total</th>
                  <th className="p-3 text-right">Revenu Cumulé (DA)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-slate-200">
                {revenueProjection.map((row) => (
                  <tr key={row.month} className="hover:bg-slate-800/30 transition-colors">
                    <td className="p-3 font-extrabold text-slate-100">{row.label}</td>
                    <td className="p-3 text-right text-slate-300">{formatDA(row.mRetail, 'DA')}</td>
                    <td className="p-3 text-right text-purple-300 font-semibold">{formatDA(row.mImporter, 'DA')}</td>
                    <td className="p-3 text-right text-emerald-400 font-extrabold">{formatDA(row.mTotal, 'DA')}</td>
                    <td className="p-3 text-right text-cyan-400 font-black">{formatDA(row.cumTotal, 'DA')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* SAAS STORES CONTENT */}
        <div className="space-y-6">
          {loadError && (
            <div className="bg-rose-500/10 border border-rose-500/30 p-4 rounded-2xl flex items-start justify-between gap-3 text-rose-300">
              <div className="flex items-start gap-3">
                <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-bold text-rose-200">Erreur lors de la récupération des boutiques</div>
                  <div className="text-xs text-rose-300/90 mt-1">{loadError}</div>
                </div>
              </div>
              <button
                onClick={loadAllData}
                className="px-3 py-1.5 bg-rose-600/30 hover:bg-rose-600/50 text-rose-200 border border-rose-500/30 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-colors shrink-0"
              >
                <RefreshCw className="w-3.5 h-3.5" /> Réessayer
              </button>
            </div>
          )}

          {/* Filters and Search */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-4">
            <div className="relative flex-1 min-w-[260px]">
              <Search className="w-4 h-4 absolute left-3.5 top-3.5 text-slate-500" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Rechercher par nom, société, email, gérant..."
                className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-purple-500 transition-colors"
              />
            </div>

            <div className="flex items-center gap-2">
              <Filter className="w-4 h-4 text-slate-400" />
              <span className="text-xs text-slate-400">Statut :</span>
              <div className="flex bg-slate-950 rounded-xl p-1 border border-slate-800">
                {(['all', 'active', 'expired', 'suspended'] as const).map((st) => (
                  <button
                    key={st}
                    onClick={() => setStatusFilter(st)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold capitalize transition-all ${
                      statusFilter === st
                        ? 'bg-purple-600 text-white shadow'
                        : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    {st === 'all'
                      ? 'Tous'
                      : st === 'active'
                      ? 'Actif'
                      : st === 'expired'
                      ? 'Expiré'
                      : 'Suspendu'}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Stores Table */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-800 bg-slate-950/50 text-slate-400 text-xs uppercase font-bold tracking-wider">
                    <th className="py-3.5 px-4">Boutique & Gérant</th>
                    <th className="py-3.5 px-4">Contact</th>
                    <th className="py-3.5 px-4">Forfait SaaS</th>
                    <th className="py-3.5 px-4">Jours Restants</th>
                    <th className="py-3.5 px-4">Statut Abonnement</th>
                    <th className="py-3.5 px-4 text-right">Actions Gérance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 text-sm">
                  {loading ? (
                    <tr>
                      <td colSpan={6} className="py-12 text-center text-slate-400">
                        Chargement des boutiques SaaS en cours...
                      </td>
                    </tr>
                  ) : loadError ? (
                    <tr>
                      <td colSpan={6} className="py-12 text-center text-rose-400">
                        <div className="flex flex-col items-center justify-center gap-2 max-w-md mx-auto">
                          <AlertTriangle className="w-8 h-8 text-rose-400" />
                          <div className="font-bold text-rose-200">Impossible de charger la liste des boutiques</div>
                          <div className="text-xs text-rose-300/80">{loadError}</div>
                          <button
                            onClick={loadAllData}
                            className="mt-2 px-3 py-1.5 bg-rose-600/30 hover:bg-rose-600/50 text-rose-200 border border-rose-500/30 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-colors"
                          >
                            <RefreshCw className="w-3.5 h-3.5" /> Réessayer le chargement
                          </button>
                        </div>
                      </td>
                    </tr>
                  ) : filteredStores.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="py-12 text-center text-slate-400">
                        Aucune boutique ne correspond à vos critères de recherche.
                      </td>
                    </tr>
                  ) : (
                    filteredStores.map((store) => {
                      const days = getDaysRemaining(store);
                      const isExpired = store.status === 'expired' || days <= 0;
                      const isSuspended = store.status === 'suspended';
                      const expDateStr = getStoreExpiryDate(store);

                      return (
                        <tr
                          key={store.id}
                          className="hover:bg-slate-800/40 transition-colors"
                        >
                          <td className="py-4 px-4">
                            <div className="flex items-center gap-3">
                              <div className="w-10 h-10 bg-slate-800 rounded-xl flex items-center justify-center font-bold text-cyan-400 shrink-0">
                                {store.storeName.substring(0, 2).toUpperCase()}
                              </div>
                              <div>
                                <div className="font-bold text-white flex items-center gap-2">
                                  <span>{store.storeName}</span>
                                  {store.id === 'superadmin-store' && (
                                    <span className="px-1.5 py-0.5 bg-purple-500/20 text-purple-300 text-[10px] rounded border border-purple-500/30 font-bold">
                                      HQ
                                    </span>
                                  )}
                                </div>
                                <div className="text-xs text-slate-400 flex items-center gap-1 mt-0.5">
                                  <User className="w-3 h-3 text-slate-500" />
                                  <span>{store.ownerName} &bull; {store.companyName}</span>
                                </div>
                                {store.paymentStatus === 'pending_verification' && (
                                  <div className="bg-yellow-500/10 border border-yellow-500/30 p-3 rounded-xl flex flex-col sm:flex-row items-center justify-between gap-3 mt-3">
                                    <span className="text-xs text-yellow-400 font-semibold">
                                      🟡 En attente de validation : Forfait {store.requestedPlan} via {store.paymentMethod?.toUpperCase()}
                                    </span>
                                    <div className="flex gap-2 shrink-0">
                                      {store.paymentReceiptUrl && (
                                        <a 
                                          href={store.paymentReceiptUrl} 
                                          target="_blank" 
                                          rel="noreferrer"
                                          className="px-2.5 py-1 bg-slate-800 text-xs text-cyan-400 rounded-lg hover:bg-slate-700 border border-slate-700"
                                        >
                                          Voir le Reçu
                                        </a>
                                      )}
                                      <button
                                        onClick={async () => {
                                          let days = 30;
                                          if (store.requestedPlan === '3 Months') days = 90;
                                          if (store.requestedPlan === '6 Months') days = 180;
                                          if (store.requestedPlan === '12 Months' || store.requestedPlan === 'Importer 12 Months') days = 365;
                                          
                                          await extendStoreSubscriptionDB(store.id, store.requestedPlan || 'Monthly', days);
                                          await updateDoc(doc(db, 'stores', store.id), { paymentStatus: 'paid' });
                                          alert('Abonnement de la boutique activé avec succès !');
                                          loadAllData();
                                        }}
                                        className="px-3 py-1 bg-emerald-600 text-xs text-white font-bold rounded-lg hover:bg-emerald-500 shadow-md"
                                      >
                                        Approuver & Activer ✔️
                                      </button>
                                    </div>
                                  </div>
                                )}
                              </div>
                            </div>
                          </td>

                          <td className="py-4 px-4">
                            <div className="text-xs text-slate-300 space-y-1">
                              <div className="flex items-center gap-1.5">
                                <Mail className="w-3.5 h-3.5 text-slate-500" />
                                <span>{store.email}</span>
                              </div>
                              <div className="flex items-center gap-1.5">
                                <Phone className="w-3.5 h-3.5 text-slate-500" />
                                <span>{store.phone}</span>
                              </div>
                            </div>
                          </td>

                          <td className="py-4 px-4">
                            <span className="px-2.5 py-1 bg-blue-500/10 text-blue-300 border border-blue-500/20 rounded-lg text-xs font-semibold">
                              {store.plan}
                            </span>
                          </td>

                          <td className="py-4 px-4">
                            <div className="flex items-center gap-2">
                              <Clock className={`w-4 h-4 ${isExpired ? 'text-red-400' : 'text-emerald-400'}`} />
                              <span className={`font-bold text-sm ${isExpired ? 'text-red-400' : 'text-white'}`}>
                                {isExpired ? '0 jour (Expiré)' : `${days} jours`}
                              </span>
                            </div>
                            <div className="text-[11px] text-slate-500 mt-0.5">
                              Fin: {expDateStr ? new Date(expDateStr).toLocaleDateString('fr-DZ') : 'N/A'}
                            </div>
                          </td>

                          <td className="py-4 px-4">
                            {isSuspended ? (
                              <span className="px-3 py-1 bg-orange-500/20 text-orange-400 border border-orange-500/40 rounded-full text-xs font-bold flex items-center gap-1.5 w-fit">
                                <XCircle className="w-3.5 h-3.5" />
                                <span>Suspendu</span>
                              </span>
                            ) : isExpired ? (
                              <span className="px-3 py-1 bg-red-500/20 text-red-400 border border-red-500/40 rounded-full text-xs font-bold flex items-center gap-1.5 w-fit">
                                <AlertTriangle className="w-3.5 h-3.5" />
                                <span>Expiré</span>
                              </span>
                            ) : (
                              <span className="px-3 py-1 bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 rounded-full text-xs font-bold flex items-center gap-1.5 w-fit">
                                <CheckCircle2 className="w-3.5 h-3.5" />
                                <span>Actif</span>
                              </span>
                            )}
                          </td>

                          <td className="py-4 px-4 text-right">
                            <div className="flex items-center justify-end gap-1.5">
                              {/* Extend / Renew Subscription */}
                              <button
                                onClick={() => {
                                  setExtendingStore(store);
                                  setExtendPlan(store.plan);
                                  setCustomDays(30);
                                }}
                                title="Renouveler / Prolonger l'abonnement"
                                className="p-2 bg-purple-600/20 hover:bg-purple-600 text-purple-300 hover:text-white rounded-lg transition-colors border border-purple-500/30"
                              >
                                <Calendar className="w-4 h-4" />
                              </button>

                              {/* Toggle Suspend / Active */}
                              {store.id !== 'superadmin-store' && (
                                <button
                                  onClick={() =>
                                    handleStatusChange(
                                      store,
                                      store.status === 'suspended' ? 'active' : 'suspended'
                                    )
                                  }
                                  title={
                                    store.status === 'suspended'
                                      ? 'Activer le compte'
                                      : 'Suspendre le compte'
                                  }
                                  className={`p-2 rounded-lg transition-colors border ${
                                    store.status === 'suspended'
                                      ? 'bg-emerald-600/20 hover:bg-emerald-600 text-emerald-300 hover:text-white border-emerald-500/30'
                                      : 'bg-orange-600/20 hover:bg-orange-600 text-orange-300 hover:text-white border-orange-500/30'
                                  }`}
                                >
                                  {store.status === 'suspended' ? (
                                    <CheckCircle2 className="w-4 h-4" />
                                  ) : (
                                    <XCircle className="w-4 h-4" />
                                  )}
                                </button>
                              )}

                              {/* Audit logs */}
                              <button
                                onClick={() => openAuditLogs(store)}
                                title="Journal d'activité & sécurité"
                                className="p-2 bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white rounded-lg transition-colors border border-slate-700"
                              >
                                <Activity className="w-4 h-4" />
                              </button>

                              {/* Delete Tenant */}
                              {store.id !== 'superadmin-store' && (
                                <button
                                  onClick={() => handleDeleteStore(store)}
                                  title="Supprimer la boutique"
                                  className="p-2 bg-red-600/20 hover:bg-red-600 text-red-300 hover:text-white rounded-lg transition-colors border border-red-500/30"
                                >
                                  <Trash2 className="w-4 h-4" />
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      {/* MODAL: EXTEND SUBSCRIPTION */}
      {extendingStore && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="max-w-md w-full bg-slate-900 border border-purple-500/40 rounded-3xl shadow-2xl overflow-hidden animate-fade-in">
            <div className="p-6 bg-slate-950/60 border-b border-slate-800 flex items-center justify-between">
              <div className="flex items-center gap-2 text-purple-400">
                <Calendar className="w-5 h-5" />
                <h3 className="font-bold text-white">Renouvellement d'Abonnement</h3>
              </div>
              <button
                onClick={() => setExtendingStore(null)}
                className="text-slate-400 hover:text-white text-sm font-bold"
              >
                &times;
              </button>
            </div>

            <form onSubmit={handleExtendSubscription} className="p-6 space-y-4">
              <div className="bg-slate-950 p-3 rounded-xl border border-slate-800 text-xs space-y-1">
                <p className="text-slate-400">Boutique sélectionnée :</p>
                <p className="font-bold text-white text-sm">{extendingStore.storeName}</p>
                <p className="text-slate-400">
                  Gérant : {extendingStore.ownerName} ({extendingStore.phone})
                </p>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-300 mb-1.5">
                  Nouveau Forfait
                </label>
                <select
                  value={extendPlan}
                  onChange={(e) => {
                    const p = e.target.value as SubscriptionPlan;
                    setExtendPlan(p);
                    if (p === 'Demo') setCustomDays(7);
                    else if (p === 'Monthly') setCustomDays(30);
                    else if (p === '3 Months') setCustomDays(90);
                    else if (p === '6 Months') setCustomDays(180);
                    else if (p === '12 Months') setCustomDays(365);
                  }}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-purple-500"
                >
                  <option value="Demo">Essai Démo (7 Jours)</option>
                  <option value="Monthly">Mensuel (30 Jours)</option>
                  <option value="3 Months">3 Mois (90 Jours)</option>
                  <option value="6 Months">6 Mois (180 Jours)</option>
                  <option value="12 Months">12 Mois / Annuel (365 Jours)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-300 mb-1.5">
                  Nombre de Jours à ajouter
                </label>
                <div className="grid grid-cols-4 gap-2 mb-2">
                  {[30, 90, 180, 365].map((d) => (
                    <button
                      key={d}
                      type="button"
                      onClick={() => setCustomDays(d)}
                      className={`py-2 text-xs font-bold rounded-xl border transition-all ${
                        customDays === d
                          ? 'bg-purple-600 text-white border-purple-400'
                          : 'bg-slate-950 text-slate-400 border-slate-800 hover:text-white'
                      }`}
                    >
                      +{d} j
                    </button>
                  ))}
                </div>
                <input
                  type="number"
                  min="1"
                  max="1000"
                  value={customDays}
                  onChange={(e) => setCustomDays(Number(e.target.value) || 30)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-purple-500"
                />
              </div>

              <div className="pt-2 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setExtendingStore(null)}
                  className="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white rounded-xl text-xs font-semibold transition-colors"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-bold rounded-xl text-xs shadow-lg shadow-purple-600/30 transition-all"
                >
                  Valider la prolongation
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: AUDIT LOGS */}
      {logsModalStore && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="max-w-2xl w-full bg-slate-900 border border-slate-800 rounded-3xl shadow-2xl overflow-hidden animate-fade-in flex flex-col max-h-[80vh]">
            <div className="p-6 bg-slate-950/60 border-b border-slate-800 flex items-center justify-between">
              <div>
                <h3 className="font-bold text-white">Journal d'activité & sécurité</h3>
                <p className="text-xs text-slate-400">
                  Magasin : <b>{logsModalStore.storeName}</b>
                </p>
              </div>
              <button
                onClick={() => setLogsModalStore(null)}
                className="text-slate-400 hover:text-white text-sm font-bold"
              >
                &times;
              </button>
            </div>

            <div className="p-6 overflow-y-auto flex-1 space-y-3">
              {auditLogs.length === 0 ? (
                <div className="py-8 text-center text-slate-400 text-sm">
                  Aucun journal d'activité enregistré pour cette boutique.
                </div>
              ) : (
                auditLogs.map((log, index) => (
                  <div
                    key={index}
                    className="p-3 bg-slate-950 rounded-xl border border-slate-800 flex items-center justify-between text-xs"
                  >
                    <div>
                      <p className="font-semibold text-white">{log.action}</p>
                      <p className="text-[11px] text-slate-400">
                        Utilisateur : {log.user} &bull; IP : {log.ip}
                      </p>
                    </div>
                    <div className="text-right text-[11px] text-slate-500">
                      <div>{log.date}</div>
                      <div>{log.time}</div>
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="p-4 bg-slate-950/80 border-t border-slate-800 flex justify-end">
              <button
                onClick={() => setLogsModalStore(null)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white rounded-xl text-xs font-semibold"
              >
                Fermer
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
