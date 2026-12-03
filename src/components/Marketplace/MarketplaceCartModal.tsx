import React, { useState } from 'react';
import {
  ShoppingCart,
  X,
  Trash2,
  Plus,
  Minus,
  CheckCircle2,
  Building2,
  Phone,
  MapPin,
  Truck,
  CreditCard,
  Send,
  Loader2,
  AlertCircle,
  ShieldCheck,
  Receipt,
} from 'lucide-react';
import {
  MarketplaceCartItem,
  MarketplaceDeliveryMethod,
  MarketplacePaymentMethod,
  StoreSettings,
} from '../../types';
import { formatDA } from '../../lib/format';
import { createMarketplaceOrderDB } from '../../lib/firebase';

const ALGERIA_WILAYAS = [
  '01 - Adrar', '02 - Chlef', '03 - Laghouat', '04 - Oum El Bouaghi', '05 - Batna',
  '06 - Béjaïa', '07 - Biskra', '08 - Béchar', '09 - Blida', '10 - Bouira',
  '11 - Tamanrasset', '12 - Tébessa', '13 - Tlemcen', '14 - Tiaret', '15 - Tizi Ouzou',
  '16 - Alger', '17 - Djelfa', '18 - Jijel', '19 - Sétif', '20 - Saïda',
  '21 - Skikda', '22 - Sidi Bel Abbès', '23 - Annaba', '24 - Guelma', '25 - Constantine',
  '26 - Médéa', '27 - Mostaganem', '28 - M\'Sila', '29 - Mascara', '30 - Ouargla',
  '31 - Oran', '32 - El Bayadh', '33 - Illizi', '34 - Bordj Bou Arreridj', '35 - Boumerdès',
  '36 - El Tarf', '37 - Tindouf', '38 - Tissemsilt', '39 - El Oued', '40 - Khenchela',
  '41 - Souk Ahras', '42 - Tipaza', '43 - Mila', '44 - Aïn Defla', '45 - Naâma',
  '46 - Aïn Témouchent', '47 - Ghardaïa', '48 - Relizane', '49 - Timimoun', '50 - Bordj Badji Mokhtar',
  '51 - Ouled Djellal', '52 - Béni Abbès', '53 - In Salah', '54 - In Guezzam', '55 - Touggourt',
  '56 - Djanet', '57 - El M\'Ghair', '58 - El Meniaa'
];

interface MarketplaceCartModalProps {
  isOpen: boolean;
  onClose: () => void;
  cartItems: MarketplaceCartItem[];
  onUpdateQty: (partId: string, delta: number) => void;
  onRemoveItem: (partId: string) => void;
  onClearCart: () => void;
  settings: StoreSettings;
  userStoreId?: string;
  onOrderCreated?: (orderId: string) => void;
}

export const MarketplaceCartModal: React.FC<MarketplaceCartModalProps> = ({
  isOpen,
  onClose,
  cartItems,
  onUpdateQty,
  onRemoveItem,
  onClearCart,
  settings,
  userStoreId,
  onOrderCreated,
}) => {
  const [buyerName, setBuyerName] = useState(settings.storeName || 'Mon Établissement');
  const [buyerPhone, setBuyerPhone] = useState(settings.phone || '');
  const [buyerWilaya, setBuyerWilaya] = useState(settings.city ? `16 - ${settings.city}` : '16 - Alger');
  const [buyerAddress, setBuyerAddress] = useState(settings.address || '');
  const [deliveryMethod, setDeliveryMethod] = useState<MarketplaceDeliveryMethod>('yalidine');
  const [paymentMethod, setPaymentMethod] = useState<MarketplacePaymentMethod>('cod');
  const [orderNotes, setOrderNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successOrderId, setSuccessOrderId] = useState<string | null>(null);

  // Group items by seller store
  interface SellerGroup {
    storeName: string;
    phone: string;
    hub: string;
    items: MarketplaceCartItem[];
  }

  const itemsBySeller = React.useMemo<Record<string, SellerGroup>>(() => {
    const groups: Record<string, SellerGroup> = {};
    cartItems.forEach((ci) => {
      const sId = ci.part.storeId || 'default-seller';
      if (!groups[sId]) {
        groups[sId] = {
          storeName: ci.part.storeName || 'Grossiste Auto',
          phone: ci.part.storePhone || '',
          hub: ci.part.regionalHubName || 'Hub Aïn M\'lila',
          items: [],
        };
      }
      groups[sId].items.push(ci);
    });
    return groups;
  }, [cartItems]);

  const grandSubtotal = cartItems.reduce((acc, ci) => {
    const price = ci.part.sellingPriceRetail || ci.part.sellingPrice || ci.part.sellingPriceWholesale || ci.part.purchasePrice || 0;
    return acc + price * ci.quantity;
  }, 0);

  const estimatedShipping = deliveryMethod === 'hub_pickup' ? 0 : 800; // Estimation moyenne livraison express
  const grandTotal = grandSubtotal + estimatedShipping;

  const handleSubmitOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (cartItems.length === 0) return;

    if (!buyerPhone || buyerPhone.trim().length < 9) {
      setError('Veuillez renseigner un numéro de téléphone valide pour la livraison.');
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      // Create an order for each seller group
      const sellerIds = Object.keys(itemsBySeller);
      let lastOrderId = '';

      for (const sellerId of sellerIds) {
        const group = itemsBySeller[sellerId];
        const groupSubtotal = group.items.reduce((sum, item) => {
          const p = item.part.sellingPriceRetail || item.part.sellingPrice || item.part.sellingPriceWholesale || 0;
          return sum + p * item.quantity;
        }, 0);

        const orderPayload = {
          buyerId: userStoreId || `buyer_${Date.now()}`,
          buyerStoreName: buyerName || 'Acheteur Pro',
          buyerPhone: buyerPhone,
          buyerWilaya: buyerWilaya,
          buyerAddress: buyerAddress || 'Livraison standard',
          sellerStoreId: sellerId,
          sellerStoreName: group.storeName,
          sellerPhone: group.phone,
          sellerHubName: group.hub,
          items: group.items.map((ci) => ({
            partId: ci.part.id,
            partName: ci.part.name,
            referenceOEM: ci.part.referenceOEM,
            brandName: ci.part.brandName || '',
            unitPrice: ci.part.sellingPriceRetail || ci.part.sellingPrice || ci.part.purchasePrice || 0,
            quantity: ci.quantity,
            totalPrice: (ci.part.sellingPriceRetail || ci.part.sellingPrice || ci.part.purchasePrice || 0) * ci.quantity,
            imageUrl: ci.part.imageUrl || '',
            compatibleModels: ci.part.compatibleModels || [],
          })),
          itemCount: group.items.reduce((s, i) => s + i.quantity, 0),
          subtotal: groupSubtotal,
          shippingFee: estimatedShipping,
          totalAmount: groupSubtotal + estimatedShipping,
          currency: settings.currencySymbol || 'DZD',
          deliveryMethod,
          paymentMethod,
          status: 'pending',
          notes: orderNotes,
        };

        const createdId = await createMarketplaceOrderDB(orderPayload);
        lastOrderId = createdId;
      }

      setSuccessOrderId(lastOrderId);
      onClearCart();
      if (onOrderCreated) {
        onOrderCreated(lastOrderId);
      }
    } catch (err: any) {
      console.error('Order creation error:', err);
      setError(err?.message || 'Échec de la création de la commande.');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
      <div className="bg-[#1e293b] border border-blue-500/40 rounded-2xl w-full max-w-2xl max-h-[92vh] flex flex-col shadow-2xl overflow-hidden">
        
        {/* Header */}
        <div className="flex items-center justify-between p-4 md:p-5 border-b border-[#334155] bg-gradient-to-r from-blue-950/70 to-slate-900">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-500/20 border border-blue-500/30 flex items-center justify-center text-blue-400">
              <ShoppingCart className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base md:text-lg font-extrabold text-white">
                Panier Bourse Pièces Auto
              </h2>
              <p className="text-xs text-slate-400">
                Commandez directement auprès des grossistes & importateurs des Hubs régionaux.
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

        {/* Content Body */}
        <div className="p-4 md:p-6 overflow-y-auto space-y-5 flex-1 custom-scrollbar">
          
          {successOrderId ? (
            <div className="p-8 text-center space-y-4 bg-emerald-500/10 border border-emerald-500/30 rounded-2xl animate-fade-in">
              <div className="w-14 h-14 bg-emerald-500/20 text-emerald-400 rounded-full flex items-center justify-center mx-auto">
                <CheckCircle2 className="w-8 h-8" />
              </div>
              <h3 className="text-lg font-extrabold text-white">
                Commande Marketplace Transmise avec Succès !
              </h3>
              <p className="text-xs text-slate-300 max-w-md mx-auto leading-relaxed">
                Le grossiste / vendeur a été notifié de votre commande. Vous pouvez suivre l'état de validation et télécharger la proforma dans votre espace "Commandes".
              </p>
              <div className="pt-2 flex justify-center gap-3">
                <button
                  type="button"
                  onClick={() => {
                    setSuccessOrderId(null);
                    onClose();
                  }}
                  className="px-6 py-2.5 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-xl shadow-lg transition-all"
                >
                  Fermer & Continuer
                </button>
              </div>
            </div>
          ) : cartItems.length === 0 ? (
            <div className="py-12 text-center space-y-3">
              <ShoppingCart className="w-12 h-12 text-slate-600 mx-auto" />
              <h3 className="text-sm font-bold text-slate-300">Votre panier est vide</h3>
              <p className="text-xs text-slate-500 max-w-xs mx-auto">
                Parcourez les offres du marché régional et cliquez sur "Ajouter au Panier" pour commander.
              </p>
            </div>
          ) : (
            <form onSubmit={handleSubmitOrder} className="space-y-6">
              
              {error && (
                <div className="p-3.5 bg-red-500/10 border border-red-500/30 rounded-xl flex items-center gap-2.5 text-xs text-red-400">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              {/* Items list grouped by seller */}
              <div className="space-y-4">
                <div className="text-xs font-extrabold text-slate-300 uppercase tracking-wider flex items-center justify-between">
                  <span>Articles sélectionnés ({cartItems.length})</span>
                  <button
                    type="button"
                    onClick={onClearCart}
                    className="text-[11px] text-red-400 hover:text-red-300 transition-colors font-medium flex items-center gap-1"
                  >
                    <Trash2 className="w-3 h-3" />
                    <span>Vider le panier</span>
                  </button>
                </div>

                {(Object.entries(itemsBySeller) as [string, SellerGroup][]).map(([sellerId, group]) => (
                  <div key={sellerId} className="bg-slate-900/70 rounded-xl border border-slate-800 p-3.5 space-y-3">
                    <div className="flex items-center justify-between border-b border-slate-800 pb-2 text-xs">
                      <div className="flex items-center gap-2 text-blue-400 font-bold">
                        <Building2 className="w-3.5 h-3.5" />
                        <span>Vendeur : {group.storeName}</span>
                      </div>
                      <span className="text-[10px] text-slate-400 bg-slate-800 px-2 py-0.5 rounded border border-slate-700">
                        {group.hub}
                      </span>
                    </div>

                    <div className="divide-y divide-slate-800">
                      {group.items.map((ci) => {
                        const price = ci.part.sellingPriceRetail || ci.part.sellingPrice || ci.part.purchasePrice || 0;
                        return (
                          <div key={ci.part.id} className="py-2.5 flex items-center justify-between gap-3 text-xs">
                            <div className="flex-1 space-y-0.5">
                              <div className="font-bold text-slate-100">{ci.part.name}</div>
                              <div className="text-[11px] text-slate-400 font-mono flex items-center gap-2">
                                <span>OEM: {ci.part.referenceOEM}</span>
                                {ci.part.brandName && (
                                  <span className="text-slate-500">• {ci.part.brandName}</span>
                                )}
                              </div>
                              <div className="text-emerald-400 font-extrabold text-xs">
                                {formatDA(price, settings.currencySymbol)} / unité
                              </div>
                            </div>

                            {/* Quantity Controls */}
                            <div className="flex items-center gap-2">
                              <div className="flex items-center bg-slate-800 border border-slate-700 rounded-lg overflow-hidden">
                                <button
                                  type="button"
                                  onClick={() => onUpdateQty(ci.part.id, -1)}
                                  className="p-1.5 hover:bg-slate-700 text-slate-300 transition-colors"
                                >
                                  <Minus className="w-3 h-3" />
                                </button>
                                <span className="px-2.5 font-bold text-slate-100 text-xs">
                                  {ci.quantity}
                                </span>
                                <button
                                  type="button"
                                  onClick={() => onUpdateQty(ci.part.id, 1)}
                                  className="p-1.5 hover:bg-slate-700 text-slate-300 transition-colors"
                                >
                                  <Plus className="w-3 h-3" />
                                </button>
                              </div>

                              <button
                                type="button"
                                onClick={() => onRemoveItem(ci.part.id)}
                                className="p-1.5 text-slate-500 hover:text-red-400 rounded-lg hover:bg-slate-800 transition-colors"
                                title="Supprimer"
                              >
                                <Trash2 className="w-3.5 h-3.5" />
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>

              {/* Delivery Details Form */}
              <div className="bg-slate-900/60 p-4 rounded-xl border border-slate-800 space-y-4">
                <div className="text-xs font-bold text-white flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-cyan-400" />
                  <span>Informations de Livraison & Contact Acheteur</span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                      Nom de votre Magasin / Acheteur
                    </label>
                    <input
                      type="text"
                      required
                      value={buyerName}
                      onChange={(e) => setBuyerName(e.target.value)}
                      className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-blue-500"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                      Numéro Téléphone / WhatsApp <span className="text-red-400">*</span>
                    </label>
                    <input
                      type="tel"
                      required
                      placeholder="0550 00 00 00"
                      value={buyerPhone}
                      onChange={(e) => setBuyerPhone(e.target.value)}
                      className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-blue-500"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                      Wilaya de Destination
                    </label>
                    <select
                      value={buyerWilaya}
                      onChange={(e) => setBuyerWilaya(e.target.value)}
                      className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-blue-500"
                    >
                      {ALGERIA_WILAYAS.map((w) => (
                        <option key={w} value={w}>
                          {w}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                      Adresse Précise / Commune
                    </label>
                    <input
                      type="text"
                      placeholder="Rue, Quartier, Local..."
                      value={buyerAddress}
                      onChange={(e) => setBuyerAddress(e.target.value)}
                      className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-blue-500"
                    />
                  </div>
                </div>

                {/* Delivery Method & Payment Method */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
                  <div>
                    <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                      Mode d'Expédition / Transport
                    </label>
                    <select
                      value={deliveryMethod}
                      onChange={(e) => setDeliveryMethod(e.target.value as MarketplaceDeliveryMethod)}
                      className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-blue-500"
                    >
                      <option value="yalidine">Yalidine Express (Livraison à Domicile / StopDesk)</option>
                      <option value="zr_express">ZR Express</option>
                      <option value="kazi_tour">Kazi Tour / Transporteur de Ligne</option>
                      <option value="hub_pickup">Retrait Direct au Hub (Aïn M'lila / El Eulma / Alger)</option>
                      <option value="personal_delivery">Livraison Propre Vendeur</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                      Mode de Règlement Préféré
                    </label>
                    <select
                      value={paymentMethod}
                      onChange={(e) => setPaymentMethod(e.target.value as MarketplacePaymentMethod)}
                      className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-blue-500"
                    >
                      <option value="cod">Paiement à la Livraison (Espèces au livreur)</option>
                      <option value="baridimob">Virement BaridiMob (Avant Expédition)</option>
                      <option value="virement_ccp">Virement Bancaire / CCP</option>
                      <option value="usdt">Crypto USDT (Binance TRC20)</option>
                      <option value="especes">Espèces au Retrait Magasin</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-slate-400 mb-1">
                    Instructions particulières pour le vendeur (Optionnel)
                  </label>
                  <input
                    type="text"
                    placeholder="Ex: Emballage renforcé, confirmation préalable de la compatibilité..."
                    value={orderNotes}
                    onChange={(e) => setOrderNotes(e.target.value)}
                    className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-slate-700 rounded-lg text-slate-100 focus:outline-none focus:border-blue-500"
                  />
                </div>
              </div>

              {/* Totals Breakdown */}
              <div className="bg-slate-900/90 p-4 rounded-xl border border-slate-800 space-y-2 text-xs">
                <div className="flex justify-between text-slate-400">
                  <span>Sous-total articles :</span>
                  <span className="font-semibold text-slate-200">
                    {formatDA(grandSubtotal, settings.currencySymbol)}
                  </span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>Frais de livraison estimés ({deliveryMethod}) :</span>
                  <span className="font-semibold text-slate-200">
                    {deliveryMethod === 'hub_pickup' ? 'Gratuit (Retrait)' : formatDA(estimatedShipping, settings.currencySymbol)}
                  </span>
                </div>
                <div className="flex justify-between text-sm font-extrabold text-white border-t border-slate-800 pt-2">
                  <span className="text-emerald-400">Total Net à Payer :</span>
                  <span className="text-emerald-400 text-base">
                    {formatDA(grandTotal, settings.currencySymbol)}
                  </span>
                </div>
              </div>

              {/* Submit Button */}
              <div className="pt-2">
                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="w-full py-3 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-extrabold text-sm rounded-xl shadow-lg flex items-center justify-center gap-2 disabled:opacity-50 transition-all cursor-pointer"
                >
                  {isSubmitting ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span>Envoi de la commande...</span>
                    </>
                  ) : (
                    <>
                      <Send className="w-4 h-4" />
                      <span>Valider & Transmettre la Commande</span>
                    </>
                  )}
                </button>
              </div>

            </form>
          )}

        </div>

      </div>
    </div>
  );
};
