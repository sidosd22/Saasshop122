import React, { useState, useEffect } from 'react';
import {
  Package,
  X,
  Clock,
  CheckCircle2,
  XCircle,
  Truck,
  Phone,
  MessageCircle,
  FileText,
  MapPin,
  Building2,
  Calendar,
  AlertTriangle,
  Loader2,
  RefreshCw,
  Search,
  ExternalLink,
  ChevronRight,
  ShieldCheck,
} from 'lucide-react';
import { MarketplaceOrder, MarketplaceOrderStatus, StoreSettings } from '../../types';
import { formatDA } from '../../lib/format';
import { getMarketplaceOrdersDB, updateMarketplaceOrderStatusDB } from '../../lib/firebase';
import jsPDF from 'jspdf';

interface MarketplaceOrdersModalProps {
  isOpen: boolean;
  onClose: () => void;
  userStoreId?: string;
  settings: StoreSettings;
  isSuperAdmin?: boolean;
}

export const MarketplaceOrdersModal: React.FC<MarketplaceOrdersModalProps> = ({
  isOpen,
  onClose,
  userStoreId,
  settings,
  isSuperAdmin = false,
}) => {
  const [activeTab, setActiveTab] = useState<'sales' | 'purchases'>(
    userStoreId ? 'sales' : 'purchases'
  );
  const [orders, setOrders] = useState<MarketplaceOrder[]>([]);
  const [loading, setLoading] = useState(false);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [actionLoadingId, setActionLoadingId] = useState<string | null>(null);

  // Dispatch modal state
  const [dispatchOrder, setDispatchOrder] = useState<MarketplaceOrder | null>(null);
  const [carrierName, setCarrierName] = useState('Yalidine Express');
  const [trackingNumber, setTrackingNumber] = useState('');

  // Reject modal state
  const [rejectOrder, setRejectOrder] = useState<MarketplaceOrder | null>(null);
  const [rejectReason, setRejectReason] = useState('Rupture de stock momentanée');

  const fetchOrders = async () => {
    setLoading(true);
    try {
      const data = await getMarketplaceOrdersDB({
        sellerStoreId: userStoreId,
        buyerId: userStoreId,
        isSuperAdmin,
      });
      setOrders(data as MarketplaceOrder[]);
    } catch (err) {
      console.error('Failed to load marketplace orders:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchOrders();
    }
  }, [isOpen, userStoreId, isSuperAdmin]);

  // Split into Sales (orders received as seller) and Purchases (orders placed as buyer)
  const filteredOrders = React.useMemo(() => {
    return orders.filter((ord) => {
      const isSale = ord.sellerStoreId === userStoreId;
      const isPurchase = ord.buyerId === userStoreId;

      if (!isSuperAdmin) {
        if (activeTab === 'sales' && !isSale) return false;
        if (activeTab === 'purchases' && !isPurchase) return false;
      }

      if (statusFilter !== 'all' && ord.status !== statusFilter) {
        return false;
      }

      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase().trim();
        const matchesNumber = (ord.orderNumber || '').toLowerCase().includes(q);
        const matchesBuyer = (ord.buyerStoreName || '').toLowerCase().includes(q);
        const matchesSeller = (ord.sellerStoreName || '').toLowerCase().includes(q);
        const matchesItems = ord.items?.some((i) => i.partName.toLowerCase().includes(q) || i.referenceOEM.toLowerCase().includes(q));
        return matchesNumber || matchesBuyer || matchesSeller || matchesItems;
      }

      return true;
    });
  }, [orders, activeTab, statusFilter, searchQuery, userStoreId, isSuperAdmin]);

  const handleUpdateStatus = async (
    orderId: string,
    newStatus: MarketplaceOrderStatus,
    extra?: { carrierName?: string; trackingNumber?: string; rejectionReason?: string }
  ) => {
    setActionLoadingId(orderId);
    try {
      await updateMarketplaceOrderStatusDB(orderId, newStatus, extra);
      setOrders((prev) =>
        prev.map((o) =>
          o.id === orderId
            ? { ...o, status: newStatus, ...(extra || {}), updatedAt: new Date().toISOString() }
            : o
        )
      );
      setDispatchOrder(null);
      setRejectOrder(null);
    } catch (err: any) {
      console.error('Failed to update status:', err);
      alert(`Erreur de mise à jour: ${err?.message || 'Erreur inconnue'}`);
    } finally {
      setActionLoadingId(null);
    }
  };

  // Generate Professional PDF Invoice / Delivery Slip
  const generateOrderPDF = (order: MarketplaceOrder) => {
    try {
      const doc = new jsPDF();
      const pageWidth = doc.internal.pageSize.getWidth();

      // Header
      doc.setFillColor(15, 23, 42); // Slate-900
      doc.rect(0, 0, pageWidth, 40, 'F');

      doc.setTextColor(255, 255, 255);
      doc.setFontSize(18);
      doc.setFont('helvetica', 'bold');
      doc.text(order.sellerStoreName || 'MAGASIN AUTO DZ', 14, 18);

      doc.setFontSize(10);
      doc.setFont('helvetica', 'normal');
      doc.text(`Hub: ${order.sellerHubName || 'Marché Régional Pièces Auto'}`, 14, 26);
      doc.text(`Tél: ${order.sellerPhone || 'N/A'}`, 14, 32);

      doc.setFontSize(14);
      doc.setFont('helvetica', 'bold');
      doc.text(`COMMANDE / BON DE LIVRAISON`, pageWidth - 14, 18, { align: 'right' });
      doc.setFontSize(10);
      doc.text(`N°: ${order.orderNumber}`, pageWidth - 14, 26, { align: 'right' });
      doc.text(`Date: ${new Date(order.createdAt).toLocaleDateString('fr-FR')}`, pageWidth - 14, 32, { align: 'right' });

      // Client Box
      doc.setTextColor(30, 41, 59);
      doc.setFillColor(241, 245, 249);
      doc.roundedRect(14, 48, pageWidth - 28, 28, 3, 3, 'F');

      doc.setFontSize(11);
      doc.setFont('helvetica', 'bold');
      doc.text('DESTINATAIRE / ACHETEUR :', 20, 56);
      doc.setFont('helvetica', 'normal');
      doc.setFontSize(10);
      doc.text(`Client / Magasin : ${order.buyerStoreName}`, 20, 63);
      doc.text(`Téléphone : ${order.buyerPhone}`, 20, 69);
      doc.text(`Destination : ${order.buyerWilaya} (${order.buyerAddress || ''})`, 110, 63);
      doc.text(`Mode Expédition : ${order.deliveryMethod?.toUpperCase()}`, 110, 69);

      // Table Header
      let y = 86;
      doc.setFillColor(30, 41, 59);
      doc.rect(14, y, pageWidth - 28, 8, 'F');
      doc.setTextColor(255, 255, 255);
      doc.setFontSize(9);
      doc.setFont('helvetica', 'bold');
      doc.text('Désignation de la pièce', 18, y + 5.5);
      doc.text('Réf OEM', 95, y + 5.5);
      doc.text('Qté', 130, y + 5.5, { align: 'center' });
      doc.text('Prix Unit.', 155, y + 5.5, { align: 'right' });
      doc.text('Total', pageWidth - 18, y + 5.5, { align: 'right' });

      // Table Rows
      y += 8;
      doc.setTextColor(30, 41, 59);
      doc.setFont('helvetica', 'normal');

      order.items?.forEach((item, index) => {
        if (index % 2 === 1) {
          doc.setFillColor(248, 250, 252);
          doc.rect(14, y, pageWidth - 28, 8, 'F');
        }
        doc.text(item.partName.substring(0, 42), 18, y + 5.5);
        doc.text(item.referenceOEM || 'N/A', 95, y + 5.5);
        doc.text(item.quantity.toString(), 130, y + 5.5, { align: 'center' });
        doc.text(formatDA(item.unitPrice, order.currency), 155, y + 5.5, { align: 'right' });
        doc.text(formatDA(item.totalPrice, order.currency), pageWidth - 18, y + 5.5, { align: 'right' });
        y += 8;
      });

      // Totals
      y += 6;
      doc.setDrawColor(203, 213, 225);
      doc.line(14, y, pageWidth - 14, y);
      y += 8;

      doc.setFont('helvetica', 'normal');
      doc.text('Sous-total :', 140, y);
      doc.text(formatDA(order.subtotal, order.currency), pageWidth - 18, y, { align: 'right' });
      y += 6;

      doc.text('Frais de livraison estimés :', 140, y);
      doc.text(formatDA(order.shippingFee, order.currency), pageWidth - 18, y, { align: 'right' });
      y += 8;

      doc.setFont('helvetica', 'bold');
      doc.setFontSize(12);
      doc.setTextColor(15, 23, 42);
      doc.text('Total Net à Payer :', 140, y);
      doc.text(formatDA(order.totalAmount, order.currency), pageWidth - 18, y, { align: 'right' });

      // Footer
      doc.setFontSize(8);
      doc.setFont('helvetica', 'italic');
      doc.setTextColor(100, 116, 139);
      doc.text(
        'Document généré automatiquement par Garage Manager DZ - Plateforme SaaS Pièces Auto B2B Maghreb.',
        pageWidth / 2,
        doc.internal.pageSize.getHeight() - 10,
        { align: 'center' }
      );

      doc.save(`Commande_${order.orderNumber}.pdf`);
    } catch (err) {
      console.error('Error generating PDF:', err);
      alert('Erreur lors de la génération du PDF.');
    }
  };

  const getStatusBadge = (status: MarketplaceOrderStatus) => {
    switch (status) {
      case 'pending':
        return (
          <span className="inline-flex items-center gap-1 text-[10px] bg-amber-500/20 text-amber-300 font-bold px-2.5 py-0.5 rounded-full border border-amber-500/40">
            <Clock className="w-3 h-3 animate-spin" />
            <span>En attente de validation</span>
          </span>
        );
      case 'accepted':
        return (
          <span className="inline-flex items-center gap-1 text-[10px] bg-blue-500/20 text-blue-300 font-bold px-2.5 py-0.5 rounded-full border border-blue-500/40">
            <CheckCircle2 className="w-3 h-3" />
            <span>Acceptée (Préparation)</span>
          </span>
        );
      case 'dispatched':
        return (
          <span className="inline-flex items-center gap-1 text-[10px] bg-indigo-500/20 text-indigo-300 font-bold px-2.5 py-0.5 rounded-full border border-indigo-500/40">
            <Truck className="w-3 h-3" />
            <span>En cours d'expédition</span>
          </span>
        );
      case 'delivered':
        return (
          <span className="inline-flex items-center gap-1 text-[10px] bg-emerald-500/20 text-emerald-300 font-bold px-2.5 py-0.5 rounded-full border border-emerald-500/40">
            <ShieldCheck className="w-3 h-3" />
            <span>Livrée avec succès</span>
          </span>
        );
      case 'rejected':
      case 'cancelled':
        return (
          <span className="inline-flex items-center gap-1 text-[10px] bg-red-500/20 text-red-300 font-bold px-2.5 py-0.5 rounded-full border border-red-500/40">
            <XCircle className="w-3 h-3" />
            <span>{status === 'rejected' ? 'Refusée' : 'Annulée'}</span>
          </span>
        );
      default:
        return null;
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
      <div className="bg-[#1e293b] border border-blue-500/40 rounded-2xl w-full max-w-4xl max-h-[92vh] flex flex-col shadow-2xl overflow-hidden">
        
        {/* Modal Header */}
        <div className="flex items-center justify-between p-4 md:p-5 border-b border-[#334155] bg-gradient-to-r from-blue-950/70 to-slate-900">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-500/20 border border-blue-500/30 flex items-center justify-center text-blue-400">
              <Package className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base md:text-lg font-extrabold text-white">
                Suivi des Commandes Marketplace B2B
              </h2>
              <p className="text-xs text-slate-400">
                Gérez vos expéditions, validations grossistes, bordereaux de transport et factures.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tab Switcher & Filter Bar */}
        <div className="p-4 border-b border-[#334155] bg-[#0f172a]/60 space-y-3">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
            <div className="flex items-center gap-1.5 p-1 bg-slate-900 rounded-xl border border-slate-800 w-full sm:w-auto">
              <button
                type="button"
                onClick={() => setActiveTab('sales')}
                className={`flex-1 sm:flex-none px-4 py-2 text-xs font-bold rounded-lg transition-all ${
                  activeTab === 'sales'
                    ? 'bg-blue-600 text-white shadow-md'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Ventes Reçues (En tant que Vendeur)
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('purchases')}
                className={`flex-1 sm:flex-none px-4 py-2 text-xs font-bold rounded-lg transition-all ${
                  activeTab === 'purchases'
                    ? 'bg-blue-600 text-white shadow-md'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Mes Achats (Commandes Passées)
              </button>
            </div>

            <button
              type="button"
              onClick={fetchOrders}
              disabled={loading}
              className="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg border border-slate-700 flex items-center gap-2 transition-colors cursor-pointer"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              <span>Actualiser</span>
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {/* Search */}
            <div className="relative">
              <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
              <input
                type="text"
                placeholder="Rechercher par N° Commande, Client, Réf OEM..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-10 pr-4 py-2 text-xs bg-[#0f172a] border border-slate-800 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500"
              />
            </div>

            {/* Status Filter */}
            <div className="relative">
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="w-full px-3.5 py-2 text-xs bg-[#0f172a] border border-slate-800 rounded-xl text-slate-100 focus:outline-none focus:border-blue-500 cursor-pointer"
              >
                <option value="all">Tous les statuts</option>
                <option value="pending">En attente de validation</option>
                <option value="accepted">Acceptée (En préparation)</option>
                <option value="dispatched">En cours d'expédition</option>
                <option value="delivered">Livrée</option>
                <option value="rejected">Refusée / Annulée</option>
              </select>
            </div>
          </div>
        </div>

        {/* Orders List Body */}
        <div className="p-4 md:p-6 overflow-y-auto space-y-4 flex-1 custom-scrollbar">
          {loading ? (
            <div className="py-16 text-center space-y-3">
              <Loader2 className="w-8 h-8 animate-spin text-blue-400 mx-auto" />
              <p className="text-xs text-slate-400">Chargement des commandes en direct...</p>
            </div>
          ) : filteredOrders.length === 0 ? (
            <div className="py-16 text-center space-y-3 bg-slate-900/40 rounded-2xl border border-slate-800">
              <Package className="w-12 h-12 text-slate-600 mx-auto" />
              <h3 className="text-sm font-bold text-slate-300">Aucune commande trouvée</h3>
              <p className="text-xs text-slate-500 max-w-xs mx-auto">
                {activeTab === 'sales'
                  ? "Vous n'avez pas encore reçu de commande pour vos pièces publiées sur le marché."
                  : "Vous n'avez passé aucune commande sur la bourse de pièces."}
              </p>
            </div>
          ) : (
            filteredOrders.map((ord) => {
              const isSeller = ord.sellerStoreId === userStoreId || isSuperAdmin;
              const isActionLoading = actionLoadingId === ord.id;

              return (
                <div
                  key={ord.id}
                  className="bg-slate-900/80 rounded-2xl border border-slate-800 hover:border-slate-700 transition-all p-4 md:p-5 space-y-4 shadow-md"
                >
                  {/* Order Header */}
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
                    <div className="flex items-center gap-2.5">
                      <span className="font-mono text-sm font-black text-blue-400 bg-blue-500/10 px-2.5 py-1 rounded-lg border border-blue-500/20">
                        {ord.orderNumber}
                      </span>
                      {getStatusBadge(ord.status)}
                    </div>

                    <div className="flex items-center gap-3 text-xs text-slate-400">
                      <span className="flex items-center gap-1">
                        <Calendar className="w-3.5 h-3.5 text-slate-500" />
                        {new Date(ord.createdAt).toLocaleDateString('fr-FR', {
                          day: '2-digit',
                          month: 'short',
                          year: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </span>
                      <span className="text-emerald-400 font-extrabold text-sm">
                        {formatDA(ord.totalAmount, ord.currency)}
                      </span>
                    </div>
                  </div>

                  {/* Parties & Route Info */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs bg-[#0f172a]/60 p-3 rounded-xl border border-slate-800">
                    <div className="space-y-1">
                      <div className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">
                        Vendeur (Hub Source)
                      </div>
                      <div className="font-bold text-slate-200 flex items-center gap-1.5">
                        <Building2 className="w-3.5 h-3.5 text-blue-400" />
                        <span>{ord.sellerStoreName}</span>
                      </div>
                      <div className="text-slate-400 text-[11px] flex items-center gap-1">
                        <MapPin className="w-3 h-3 text-cyan-400" />
                        <span>{ord.sellerHubName || "Aïn M'lila"}</span>
                      </div>
                    </div>

                    <div className="space-y-1">
                      <div className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">
                        Acheteur & Destination
                      </div>
                      <div className="font-bold text-slate-200 flex items-center gap-1.5">
                        <Building2 className="w-3.5 h-3.5 text-emerald-400" />
                        <span>{ord.buyerStoreName}</span>
                      </div>
                      <div className="text-slate-400 text-[11px] flex items-center gap-1">
                        <MapPin className="w-3 h-3 text-emerald-400" />
                        <span>{ord.buyerWilaya} - {ord.buyerAddress || 'Livraison standard'}</span>
                      </div>
                    </div>
                  </div>

                  {/* Items List */}
                  <div className="space-y-2">
                    <div className="text-[11px] font-extrabold text-slate-400 uppercase tracking-wider">
                      Pièces commandées ({ord.items?.length || 0})
                    </div>
                    <div className="divide-y divide-slate-800/80 bg-slate-950/40 rounded-xl p-2.5 border border-slate-800/80">
                      {ord.items?.map((it, idx) => (
                        <div key={idx} className="py-1.5 flex items-center justify-between text-xs">
                          <div className="space-y-0.5">
                            <span className="font-bold text-slate-200">{it.partName}</span>
                            <span className="text-[11px] text-slate-500 font-mono block">
                              OEM: {it.referenceOEM} {it.brandName ? `• ${it.brandName}` : ''}
                            </span>
                          </div>
                          <div className="text-right">
                            <span className="font-semibold text-slate-300">
                              {it.quantity} x {formatDA(it.unitPrice, ord.currency)}
                            </span>
                            <span className="block font-bold text-emerald-400 text-[11px]">
                              = {formatDA(it.totalPrice, ord.currency)}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Carrier & Tracking Info if Dispatched */}
                  {ord.trackingNumber && (
                    <div className="p-3 bg-indigo-500/10 border border-indigo-500/30 rounded-xl text-xs flex items-center justify-between">
                      <div className="flex items-center gap-2 text-indigo-300 font-bold">
                        <Truck className="w-4 h-4" />
                        <span>Expédié via {ord.carrierName || 'Yalidine Express'}</span>
                      </div>
                      <div className="font-mono text-slate-200 bg-indigo-950 px-2 py-0.5 rounded border border-indigo-500/40">
                        N° Suivi : {ord.trackingNumber}
                      </div>
                    </div>
                  )}

                  {/* Rejection Reason if Rejected */}
                  {ord.rejectionReason && (
                    <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-xl text-xs text-red-300">
                      <span className="font-bold">Motif du refus : </span>
                      {ord.rejectionReason}
                    </div>
                  )}

                  {/* Actions Toolbar */}
                  <div className="pt-2 border-t border-slate-800 flex flex-wrap items-center justify-between gap-3">
                    
                    {/* Communication and PDF Export */}
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => generateOrderPDF(ord)}
                        className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold rounded-lg border border-slate-700 flex items-center gap-1.5 transition-colors cursor-pointer"
                        title="Imprimer Bon de Commande / Facture Proforma"
                      >
                        <FileText className="w-3.5 h-3.5 text-blue-400" />
                        <span>Bon de Commande PDF</span>
                      </button>

                      {/* WhatsApp Contact */}
                      <a
                        href={`https://wa.me/${(isSeller ? ord.buyerPhone : ord.sellerPhone || '213550000000').replace(/[^0-9]/g, '')}?text=${encodeURIComponent(
                          `Bonjour, je vous contacte au sujet de la commande #${ord.orderNumber} sur Garage Manager DZ.`
                        )}`}
                        target="_blank"
                        rel="noreferrer"
                        className="px-3 py-1.5 bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-400 text-xs font-bold rounded-lg border border-emerald-500/40 flex items-center gap-1.5 transition-colors"
                      >
                        <MessageCircle className="w-3.5 h-3.5" />
                        <span>WhatsApp ({isSeller ? 'Acheteur' : 'Vendeur'})</span>
                      </a>

                      <a
                        href={`tel:${isSeller ? ord.buyerPhone : ord.sellerPhone}`}
                        className="px-2.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg border border-slate-700 flex items-center gap-1 transition-colors"
                      >
                        <Phone className="w-3.5 h-3.5 text-cyan-400" />
                      </a>
                    </div>

                    {/* Status Workflow Actions */}
                    <div className="flex items-center gap-2">
                      {isSeller && ord.status === 'pending' && (
                        <>
                          <button
                            type="button"
                            disabled={isActionLoading}
                            onClick={() => handleUpdateStatus(ord.id, 'accepted')}
                            className="px-4 py-1.5 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-lg shadow transition-all flex items-center gap-1.5 cursor-pointer disabled:opacity-50"
                          >
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            <span>Accepter la commande</span>
                          </button>

                          <button
                            type="button"
                            disabled={isActionLoading}
                            onClick={() => setRejectOrder(ord)}
                            className="px-3 py-1.5 bg-slate-800 hover:bg-red-500/20 text-red-400 text-xs font-bold rounded-lg border border-slate-700 transition-all cursor-pointer disabled:opacity-50"
                          >
                            Refuser
                          </button>
                        </>
                      )}

                      {isSeller && ord.status === 'accepted' && (
                        <button
                          type="button"
                          disabled={isActionLoading}
                          onClick={() => setDispatchOrder(ord)}
                          className="px-4 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg shadow transition-all flex items-center gap-1.5 cursor-pointer disabled:opacity-50"
                        >
                          <Truck className="w-3.5 h-3.5" />
                          <span>Marquer comme Expédiée</span>
                        </button>
                      )}

                      {ord.status === 'dispatched' && (
                        <button
                          type="button"
                          disabled={isActionLoading}
                          onClick={() => handleUpdateStatus(ord.id, 'delivered')}
                          className="px-4 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-lg shadow transition-all flex items-center gap-1.5 cursor-pointer disabled:opacity-50"
                        >
                          <ShieldCheck className="w-3.5 h-3.5" />
                          <span>Confirmer Réception / Livraison</span>
                        </button>
                      )}

                      {!isSeller && ord.status === 'pending' && (
                        <button
                          type="button"
                          disabled={isActionLoading}
                          onClick={() => handleUpdateStatus(ord.id, 'cancelled')}
                          className="px-3 py-1.5 bg-slate-800 hover:bg-red-500/20 text-red-400 text-xs font-bold rounded-lg border border-slate-700 transition-all cursor-pointer"
                        >
                          Annuler ma commande
                        </button>
                      )}
                    </div>

                  </div>

                </div>
              );
            })
          )}
        </div>

        {/* Modal Footer */}
        <div className="p-3 md:p-4 border-t border-[#334155] bg-slate-900/90 flex items-center justify-between">
          <div className="text-[11px] text-slate-500">
            Total : {filteredOrders.length} commande(s) affichée(s)
          </div>
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg transition-colors cursor-pointer"
          >
            Fermer
          </button>
        </div>

      </div>

      {/* Dispatch Modal Subdialog */}
      {dispatchOrder && (
        <div className="fixed inset-0 z-60 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
          <div className="bg-[#1e293b] border border-indigo-500/40 rounded-2xl w-full max-w-md p-5 space-y-4 shadow-2xl">
            <h3 className="text-sm font-extrabold text-white flex items-center gap-2">
              <Truck className="w-4 h-4 text-indigo-400" />
              <span>Expédition Commande #{dispatchOrder.orderNumber}</span>
            </h3>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                  Société de Livraison / Transporteur
                </label>
                <select
                  value={carrierName}
                  onChange={(e) => setCarrierName(e.target.value)}
                  className="w-full px-3 py-2 bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-indigo-500"
                >
                  <option value="Yalidine Express">Yalidine Express</option>
                  <option value="ZR Express">ZR Express</option>
                  <option value="Kazi Tour">Kazi Tour</option>
                  <option value="Autre Transporteur">Autre Transporteur Régional</option>
                </select>
              </div>

              <div>
                <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                  Numéro de Suivi / Bordereau de Colis
                </label>
                <input
                  type="text"
                  placeholder="Ex: YAL-94829103"
                  value={trackingNumber}
                  onChange={(e) => setTrackingNumber(e.target.value)}
                  className="w-full px-3 py-2 bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-indigo-500"
                />
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setDispatchOrder(null)}
                className="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg"
              >
                Annuler
              </button>
              <button
                type="button"
                onClick={() =>
                  handleUpdateStatus(dispatchOrder.id, 'dispatched', {
                    carrierName,
                    trackingNumber,
                  })
                }
                className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg shadow"
              >
                Valider l'expédition
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Reject Modal Subdialog */}
      {rejectOrder && (
        <div className="fixed inset-0 z-60 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
          <div className="bg-[#1e293b] border border-red-500/40 rounded-2xl w-full max-w-md p-5 space-y-4 shadow-2xl">
            <h3 className="text-sm font-extrabold text-white flex items-center gap-2">
              <XCircle className="w-4 h-4 text-red-400" />
              <span>Refuser la Commande #{rejectOrder.orderNumber}</span>
            </h3>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                  Motif du Refus
                </label>
                <select
                  value={rejectReason}
                  onChange={(e) => setRejectReason(e.target.value)}
                  className="w-full px-3 py-2 bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-red-500"
                >
                  <option value="Rupture de stock momentanée">Rupture de stock momentanée</option>
                  <option value="Prix ou référence obsolète">Prix ou référence obsolète</option>
                  <option value="Impossibilité de livraison dans cette wilaya">Impossibilité de livraison dans cette wilaya</option>
                  <option value="Quantité minimale non atteinte">Quantité minimale non atteinte</option>
                </select>
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setRejectOrder(null)}
                className="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg"
              >
                Annuler
              </button>
              <button
                type="button"
                onClick={() =>
                  handleUpdateStatus(rejectOrder.id, 'rejected', {
                    rejectionReason: rejectReason,
                  })
                }
                className="px-4 py-2 bg-red-600 hover:bg-red-500 text-white text-xs font-bold rounded-lg shadow"
              >
                Confirmer le refus
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
