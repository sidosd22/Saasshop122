import {
  AlertCircle,
  Barcode,
  CheckCircle2,
  CreditCard,
  FileText,
  Minus,
  Plus,
  Printer,
  Receipt,
  RotateCcw,
  Search,
  ShoppingCart,
  Trash2,
  UserCheck,
  Wallet
} from 'lucide-react';
import React, { useMemo, useState } from 'react';
import { generateInvoicePDF } from '../../lib/pdfGenerator';
import { AutoPart, Customer, PaymentMethod, Sale, SaleItem, StoreSettings, User } from '../../types';
import { formatDA } from '../../lib/format';
import { useLanguage } from '../../context/LanguageContext';

interface POSProps {
  parts: AutoPart[];
  customers: Customer[];
  currentUser: User;
  settings: StoreSettings;
  onCompleteSale: (sale: Sale) => void;
}

export const POS: React.FC<POSProps> = ({
  parts,
  customers,
  currentUser,
  settings,
  onCompleteSale,
}) => {
  const { t } = useLanguage();
  const [cart, setCart] = useState<SaleItem[]>([]);
  const [selectedCustomerId, setSelectedCustomerId] = useState<string>('passager');
  const [priceType, setPriceType] = useState<'retail' | 'wholesale'>('retail');
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>('especes');
  const [discountGlobal, setDiscountGlobal] = useState<number>(0);
  const [paidAmountInput, setPaidAmountInput] = useState<string>('');
  const [posSearchQuery, setPosSearchQuery] = useState<string>('');
  const [notesInput, setNotesInput] = useState<string>('');
  const [lastCreatedSale, setLastCreatedSale] = useState<Sale | null>(null);

  // Filter parts for POS selector
  const filteredParts = useMemo(() => {
    const q = posSearchQuery.toLowerCase().trim();
    if (!q) return parts.slice(0, 16);
    return parts.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        p.referenceOEM.toLowerCase().includes(q) ||
        p.barcode.toLowerCase().includes(q) ||
        p.compatibleModels.some((m) => m.toLowerCase().includes(q))
    );
  }, [parts, posSearchQuery]);

  // Handle direct barcode scanner enter
  const handleBarcodeSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!posSearchQuery.trim()) return;

    const matchedPart = parts.find(
      (p) =>
        p.barcode === posSearchQuery.trim() ||
        p.referenceOEM.toLowerCase() === posSearchQuery.trim().toLowerCase()
    );

    if (matchedPart) {
      addToCart(matchedPart);
      setPosSearchQuery('');
    }
  };

  // Cart operations
  const addToCart = (part: AutoPart) => {
    if (part.stockQuantity <= 0) {
      alert(`${t('stock.outOfStock')}: "${part.name}"`);
    }

    const unitPrice = priceType === 'retail' ? part.sellingPriceRetail : part.sellingPriceWholesale;
    const existingIndex = cart.findIndex((item) => item.partId === part.id);

    if (existingIndex >= 0) {
      const updated = [...cart];
      const newQty = updated[existingIndex].quantity + 1;
      updated[existingIndex].quantity = newQty;
      updated[existingIndex].totalPrice = (updated[existingIndex].unitPrice - updated[existingIndex].discount) * newQty;
      setCart(updated);
    } else {
      const newItem: SaleItem = {
        partId: part.id,
        partName: part.name,
        referenceOEM: part.referenceOEM,
        barcode: part.barcode,
        unitPrice,
        purchasePrice: part.purchasePrice,
        quantity: 1,
        discount: 0,
        totalPrice: unitPrice,
      };
      setCart([...cart, newItem]);
    }
  };

  const updateCartQty = (partId: string, delta: number) => {
    setCart((prev) =>
      prev
        .map((item) => {
          if (item.partId === partId) {
            const newQty = item.quantity + delta;
            if (newQty <= 0) return null;
            return {
              ...item,
              quantity: newQty,
              totalPrice: (item.unitPrice - item.discount) * newQty,
            };
          }
          return item;
        })
        .filter(Boolean) as SaleItem[]
    );
  };

  const removeFromCart = (partId: string) => {
    setCart(cart.filter((i) => i.partId !== partId));
  };

  const clearCart = () => {
    setCart([]);
    setDiscountGlobal(0);
    setPaidAmountInput('');
    setNotesInput('');
  };

  // Cart Calculations
  const subtotal = useMemo(() => {
    return cart.reduce((sum, item) => sum + item.unitPrice * item.quantity, 0);
  }, [cart]);

  const itemsDiscountTotal = useMemo(() => {
    return cart.reduce((sum, item) => sum + item.discount * item.quantity, 0);
  }, [cart]);

  const grandTotal = useMemo(() => {
    return Math.max(0, subtotal - itemsDiscountTotal - discountGlobal);
  }, [subtotal, itemsDiscountTotal, discountGlobal]);

  const paidAmount = useMemo(() => {
    if (!paidAmountInput) return paymentMethod === 'credit' ? 0 : grandTotal;
    return Number(paidAmountInput);
  }, [paidAmountInput, grandTotal, paymentMethod]);

  const dueAmount = useMemo(() => {
    return Math.max(0, grandTotal - paidAmount);
  }, [grandTotal, paidAmount]);

  const changeAmount = useMemo(() => {
    return Math.max(0, paidAmount - grandTotal);
  }, [paidAmount, grandTotal]);

  // Submit Sale
  const handleFinalizeSale = () => {
    if (cart.length === 0) return alert(t('pos.emptyCart'));

    const selectedCustomer = customers.find((c) => c.id === selectedCustomerId);
    const customerName = selectedCustomer ? selectedCustomer.name : t('pos.walkInCustomer');

    const newSale: Sale = {
      id: `sal-${Date.now()}`,
      invoiceNumber: `FAC-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`,
      date: new Date().toISOString(),
      customerId: selectedCustomer?.id,
      customerName,
      items: cart,
      subtotal,
      discountTotal: itemsDiscountTotal + discountGlobal,
      totalAmount: grandTotal,
      paidAmount,
      dueAmount,
      paymentMethod,
      status: dueAmount === 0 ? 'payee' : paidAmount > 0 ? 'partielle' : 'credit',
      createdByUserId: currentUser.id,
      createdByName: currentUser.name,
      notes: notesInput,
    };

    onCompleteSale(newSale);
    setLastCreatedSale(newSale);
    clearCart();
  };

  return (
    <div className="space-y-4 animate-fade-in pb-12">
      
      {/* Header Bar */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            {t('pos.title')}
            <span className="text-[10px] font-extrabold px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              DZ-Auto POS
            </span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            {t('pos.barcodeScannerSub')}
          </p>
        </div>

        {/* Tarif Switcher */}
        <div className="flex items-center gap-1 bg-[#0f172a] p-1 rounded-lg border border-[#334155]">
          <button
            onClick={() => setPriceType('retail')}
            className={`px-3 py-1.5 rounded text-xs font-bold transition-all cursor-pointer ${
              priceType === 'retail'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {t('pos.priceRetail')}
          </button>
          <button
            onClick={() => setPriceType('wholesale')}
            className={`px-3 py-1.5 rounded text-xs font-bold transition-all cursor-pointer ${
              priceType === 'wholesale'
                ? 'bg-purple-600 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            {t('pos.priceWholesale')}
          </button>
        </div>
      </div>

      {/* Main Split Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        
        {/* Left Side (7 cols): Catalog / Barcode search & Product grid */}
        <div className="lg:col-span-7 space-y-4">
          
          {/* Barcode / Search Box */}
          <form onSubmit={handleBarcodeSubmit} className="relative">
            <div className="relative">
              <Barcode className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-blue-400" />
              <input
                type="text"
                autoFocus
                value={posSearchQuery}
                onChange={(e) => setPosSearchQuery(e.target.value)}
                placeholder={t('pos.scanBarcodePlaceholder')}
                className="w-full pl-11 pr-24 py-3 text-xs font-medium bg-[#1e293b] border border-[#334155] focus:border-blue-500 rounded-xl text-slate-100 placeholder-slate-400 focus:outline-none transition-all"
              />
              <button
                type="submit"
                className="absolute right-2 top-1/2 -translate-y-1/2 px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg transition-colors cursor-pointer"
              >
                {t('common.details')}
              </button>
            </div>
          </form>

          {/* Parts Quick Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-[600px] overflow-y-auto pr-1">
            {filteredParts.map((part) => {
              const price = priceType === 'retail' ? part.sellingPriceRetail : part.sellingPriceWholesale;

              return (
                <div
                  key={part.id}
                  onClick={() => addToCart(part)}
                  className="bg-[#1e293b] p-3.5 rounded-xl border border-[#334155] hover:border-blue-500/50 transition-all cursor-pointer group flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-bold text-xs text-slate-100 group-hover:text-blue-400 line-clamp-2">
                        {part.name}
                      </span>
                      <span
                        className={`text-[10px] font-extrabold px-1.5 py-0.5 rounded ${
                          part.stockQuantity <= part.minStockAlert
                            ? 'bg-red-500/20 text-red-400'
                            : 'bg-emerald-500/20 text-emerald-400'
                        }`}
                      >
                        {t('stock.stock')}: <span dir="ltr" className="inline-block font-mono">{part.stockQuantity}</span>
                      </span>
                    </div>

                    <div className="text-[11px] font-mono text-blue-400 mt-1">
                      OEM: <span dir="ltr" className="inline-block">{part.referenceOEM}</span>
                    </div>

                    <div className="text-[10px] text-slate-400 mt-0.5 truncate">
                      {part.compatibleModels.slice(0, 2).join(', ')}
                    </div>
                  </div>

                  <div className="mt-3 pt-2 border-t border-[#334155] flex items-center justify-between">
                    <span className="text-[10px] font-semibold text-slate-400">
                      {t('pos.shelf')}: <span dir="ltr" className="font-mono">{part.locationShelf || 'A-01'}</span>
                    </span>
                    <span className="text-xs font-extrabold text-slate-100">
                      <span dir="ltr" className="inline-block font-mono">
                        {formatDA(price, settings.currencySymbol)}
                      </span>
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

        </div>

        {/* Right Side (5 cols): Active Sale Cart & Checkout */}
        <div className="lg:col-span-5 bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col justify-between space-y-4">
          
          {/* Cart Header */}
          <div className="flex items-center justify-between pb-3 border-b border-[#334155]">
            <h3 className="font-bold text-sm text-slate-100 flex items-center gap-2">
              <ShoppingCart className="w-4 h-4 text-blue-400" />
              {t('pos.cart')} (<span dir="ltr" className="font-mono">{cart.reduce((sum, i) => sum + i.quantity, 0)}</span> {t('pos.itemsCount')})
            </h3>

            {cart.length > 0 && (
              <button
                onClick={clearCart}
                className="text-xs text-red-400 hover:text-red-300 font-semibold flex items-center gap-1 cursor-pointer"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                {t('pos.clearCartBtn')}
              </button>
            )}
          </div>

          {/* Customer Selection */}
          <div>
            <label className="block text-xs font-bold text-slate-300 mb-1">
              {t('pos.customerLabel')}
            </label>
            <select
              value={selectedCustomerId}
              onChange={(e) => setSelectedCustomerId(e.target.value)}
              className="w-full px-3 py-2 text-xs font-semibold bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none cursor-pointer"
            >
              <option value="passager">{t('pos.walkInCustomer')}</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.type}) {c.debt > 0 ? `- ${formatDA(c.debt, settings.currencySymbol)}` : ''}
                </option>
              ))}
            </select>
          </div>

          {/* Cart Items List */}
          <div className="space-y-2 flex-1 max-h-64 overflow-y-auto pr-1">
            {cart.length === 0 ? (
              <div className="text-center py-10 text-slate-400 text-xs">
                {t('pos.cartEmptyMessage')}
              </div>
            ) : (
              cart.map((item) => (
                <div
                  key={item.partId}
                  className="p-2.5 bg-[#0f172a] rounded-lg flex items-center justify-between gap-2 border border-[#334155]"
                >
                  <div className="flex-1 min-w-0">
                    <div className="font-bold text-xs text-slate-100 truncate">
                      {item.partName}
                    </div>
                    <div className="text-[10px] text-slate-400">
                      {t('pos.unitPriceShort')} <span dir="ltr" className="inline-block font-mono">{formatDA(item.unitPrice, settings.currencySymbol)}</span>
                    </div>
                  </div>

                  {/* Quantity Controls */}
                  <div className="flex items-center gap-1">
                    <button
                      onClick={() => updateCartQty(item.partId, -1)}
                      className="p-1 hover:bg-[#334155] rounded text-slate-300 cursor-pointer"
                    >
                      <Minus className="w-3 h-3" />
                    </button>
                    <span className="font-extrabold text-xs w-6 text-center text-slate-100 font-mono" dir="ltr">
                      {item.quantity}
                    </span>
                    <button
                      onClick={() => updateCartQty(item.partId, 1)}
                      className="p-1 hover:bg-[#334155] rounded text-slate-300 cursor-pointer"
                    >
                      <Plus className="w-3 h-3" />
                    </button>
                  </div>

                  <div className="text-right min-w-[4.5rem]">
                    <div className="font-extrabold text-xs text-slate-100 font-mono" dir="ltr">
                      {formatDA(item.totalPrice, settings.currencySymbol)}
                    </div>
                  </div>

                  <button
                    onClick={() => removeFromCart(item.partId)}
                    className="p-1 text-slate-400 hover:text-red-400 cursor-pointer"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>

          {/* Payment & Totals Footer */}
          <div className="pt-3 border-t border-[#334155] space-y-3">
            
            {/* Payment Method Selector */}
            <div className="grid grid-cols-4 gap-1.5">
              {(
                [
                  { id: 'especes', labelKey: 'pos.paymentCash' },
                  { id: 'cheque', labelKey: 'pos.paymentCheck' },
                  { id: 'virement_ccp', labelKey: 'pos.paymentCcp' },
                  { id: 'credit', labelKey: 'pos.paymentCredit' },
                ] as const
              ).map((method) => (
                <button
                  key={method.id}
                  type="button"
                  onClick={() => setPaymentMethod(method.id)}
                  className={`py-1.5 px-2 text-[11px] font-bold rounded-lg border transition-all cursor-pointer ${
                    paymentMethod === method.id
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-[#0f172a] text-slate-300 border-[#334155]'
                  }`}
                >
                  {t(method.labelKey)}
                </button>
              ))}
            </div>

            {/* Paid Amount Input */}
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-[11px] font-semibold text-slate-400 mb-0.5">
                  {t('pos.globalDiscount')} ({settings.currencySymbol})
                </label>
                <input
                  type="number"
                  min={0}
                  value={discountGlobal || ''}
                  onChange={(e) => setDiscountGlobal(Number(e.target.value))}
                  placeholder={`0 ${settings.currencySymbol}`}
                  className="w-full px-2.5 py-1.5 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-[11px] font-semibold text-slate-400 mb-0.5">
                  {t('pos.amountGiven')} ({settings.currencySymbol})
                </label>
                <input
                  type="number"
                  min={0}
                  value={paidAmountInput}
                  onChange={(e) => setPaidAmountInput(e.target.value)}
                  placeholder={`${grandTotal} ${settings.currencySymbol}`}
                  className="w-full px-2.5 py-1.5 text-xs font-bold bg-[#0f172a] border border-[#334155] rounded-lg text-emerald-400 focus:outline-none"
                />
              </div>
            </div>

            {/* Calculations Breakdown */}
            <div className="p-3 bg-[#0f172a] rounded-lg space-y-1.5 text-xs border border-[#334155]">
              <div className="flex justify-between text-slate-400">
                <span>{t('pos.subtotal')}:</span>
                <span dir="ltr" className="inline-block font-mono">{formatDA(subtotal, settings.currencySymbol)}</span>
              </div>

              {discountGlobal > 0 && (
                <div className="flex justify-between text-red-400 font-semibold">
                  <span>{t('pos.discount')}:</span>
                  <span dir="ltr" className="inline-block font-mono">- {formatDA(discountGlobal, settings.currencySymbol)}</span>
                </div>
              )}

              <div className="flex justify-between text-base font-extrabold text-slate-100 pt-1 border-t border-[#334155]">
                <span>{t('pos.netToPay')}</span>
                <span className="text-emerald-400" dir="ltr">
                  <span className="inline-block font-mono">
                    {formatDA(grandTotal, settings.currencySymbol)}
                  </span>
                </span>
              </div>

              {dueAmount > 0 && (
                <div className="flex justify-between text-red-400 font-bold text-xs pt-1">
                  <span>{t('pos.dueDebt')}</span>
                  <span dir="ltr" className="inline-block font-mono">{formatDA(dueAmount, settings.currencySymbol)}</span>
                </div>
              )}

              {changeAmount > 0 && (
                <div className="flex justify-between text-blue-400 font-bold text-xs pt-1">
                  <span>{t('pos.changeDue')}</span>
                  <span dir="ltr" className="inline-block font-mono">{formatDA(changeAmount, settings.currencySymbol)}</span>
                </div>
              )}
            </div>

            {/* Checkout Button */}
            <button
              onClick={handleFinalizeSale}
              disabled={cart.length === 0}
              className="w-full py-3 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-extrabold text-xs rounded-lg shadow-md transition-all flex items-center justify-center gap-2 active:scale-95 cursor-pointer"
            >
              <CheckCircle2 className="w-4 h-4" />
              <span>{t('pos.checkoutBtn')} (<span dir="ltr" className="inline-block font-mono">{formatDA(grandTotal, settings.currencySymbol)}</span>)</span>
            </button>

            {/* Last Sale Print Prompt */}
            {lastCreatedSale && (
              <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-lg flex items-center justify-between text-xs text-emerald-400">
                <span>{t('pos.invoiceCreatedSuccess')} <b dir="ltr">{lastCreatedSale.invoiceNumber}</b></span>
                <button
                  onClick={() => generateInvoicePDF(lastCreatedSale, settings)}
                  className="px-3 py-1 bg-emerald-600 text-white rounded font-bold flex items-center gap-1 hover:bg-emerald-500 cursor-pointer"
                >
                  <FileText className="w-3.5 h-3.5" />
                  <span>{t('pos.printPdfBtn')}</span>
                </button>
              </div>
            )}

          </div>

        </div>

      </div>

    </div>
  );
};
