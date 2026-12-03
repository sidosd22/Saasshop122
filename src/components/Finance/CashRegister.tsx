import { ArrowDownRight, ArrowUpRight, Plus, Wallet } from 'lucide-react';
import React, { useState } from 'react';
import { CashTransaction, StoreSettings, User } from '../../types';
import { formatDA, formatNumber, isolateText } from '../../lib/format';
import { useLanguage } from '../../context/LanguageContext';

interface CashRegisterProps {
  transactions: CashTransaction[];
  cashBalance: number;
  settings: StoreSettings;
  currentUser: User;
  onAddTransaction: (trans: CashTransaction) => void;
}

export const CashRegister: React.FC<CashRegisterProps> = ({
  transactions,
  cashBalance,
  settings,
  currentUser,
  onAddTransaction,
}) => {
  const { language, t, isRTL } = useLanguage();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [type, setType] = useState<'depense' | 'fond_caisses' | 'retrait'>('depense');
  const [category, setCategory] = useState('Loyer');
  const [amount, setAmount] = useState<number>(1000);
  const [description, setDescription] = useState('');

  const handleAddTransaction = (e: React.FormEvent) => {
    e.preventDefault();
    if (amount <= 0) {
      alert(language === 'ar' ? 'يرجى إدخال مبلغ صحيح' : 'Saisissez un montant valide');
      return;
    }

    const finalAmount = type === 'depense' || type === 'retrait' ? -Math.abs(amount) : Math.abs(amount);

    const newTrans: CashTransaction = {
      id: `csh-${Date.now()}`,
      date: new Date().toISOString(),
      type: type === 'depense' ? 'depense' : 'fond_caisses',
      category: category || 'Divers',
      amount: finalAmount,
      description: description || category,
      performedBy: currentUser.name,
    };

    onAddTransaction(newTrans);
    setIsModalOpen(false);
    setDescription('');
    setAmount(1000);
  };

  return (
    <div className="space-y-5 animate-fade-in pb-12">
      
      {/* Header */}
      <div className="bg-[#1e293b] p-5 rounded-xl border border-[#334155] flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 flex items-center gap-2">
            <Wallet className="w-5 h-5 text-emerald-400" />
            <span>{language === 'ar' ? 'إدارة الصندوق ومتابعة المصاريف' : 'Gestion de la Caisse & Suivi des Dépenses'}</span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            {language === 'ar' ? 'حركات السيولة النقدية، رأس مال الصندوق، المقبوضات ومصاريف المحل' : "Mouvements d'espèces, fond de caisse initial, encaissements et dépenses du magasin"}
          </p>
        </div>

        <button
          onClick={() => setIsModalOpen(true)}
          className="flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-lg shadow-md transition-all cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          <span>{language === 'ar' ? '+ حركة صندوق جديدة' : 'Nouveau Mouvement de Caisse'}</span>
        </button>
      </div>

      {/* Cash Balance Banner */}
      <div className="bg-[#1e293b] p-6 rounded-xl border border-emerald-500/30 text-white shadow-xl flex items-center justify-between">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-emerald-400">
            {language === 'ar' ? 'الرصيد الحالي للصندوق النقدي' : 'Solde Actuel de la Caisse'}
          </span>
          <div className="text-3xl font-extrabold mt-1 tracking-tight text-slate-100" dir="ltr">
            {formatDA(cashBalance, settings.currencySymbol)}
          </div>
        </div>

        <div className="p-3 bg-emerald-500/10 text-emerald-400 rounded-xl border border-emerald-500/20">
          <Wallet className="w-8 h-8" />
        </div>
      </div>

      {/* Transactions List */}
      <div className="bg-[#1e293b] rounded-xl border border-[#334155] shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#0f172a] text-slate-300 font-bold border-b border-[#334155] uppercase tracking-wider text-[11px]">
                <th className="p-3.5">{language === 'ar' ? 'التاريخ والوقت' : 'Date & Heure'}</th>
                <th className="p-3.5">{language === 'ar' ? 'الفئة' : 'Catégorie'}</th>
                <th className="p-3.5">{language === 'ar' ? 'البيان / الوصف' : 'Description'}</th>
                <th className="p-3.5">{language === 'ar' ? 'المسؤول' : 'Opérateur'}</th>
                <th className="p-3.5 text-right">{language === 'ar' ? 'المبلغ' : 'Montant'}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#334155] text-slate-200">
              {transactions.length === 0 ? (
                <tr>
                  <td colSpan={5} className="p-8 text-center text-slate-400">
                    {language === 'ar' ? 'لا توجد حركات مسجلة في الصندوق حالياً' : 'Aucun mouvement enregistré dans la caisse.'}
                  </td>
                </tr>
              ) : (
                transactions.map((t) => {
                  const isPositive = t.amount > 0;

                  return (
                    <tr key={t.id} className="hover:bg-[#0f172a]/50">
                      <td className="p-3.5 font-bold text-slate-100" dir="ltr">
                        {new Date(t.date).toLocaleDateString('fr-FR')} {new Date(t.date).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}
                      </td>

                      <td className="p-3.5">
                        <span className="font-semibold text-slate-200">
                          {t.category}
                        </span>
                      </td>

                      <td className="p-3.5 text-slate-400">
                        {t.description}
                      </td>

                      <td className="p-3.5 text-slate-400">
                        {t.performedBy}
                      </td>

                      <td className="p-3.5 text-right font-extrabold text-sm" dir="ltr">
                        <span className={isPositive ? 'text-emerald-400' : 'text-red-400'}>
                          {isPositive ? '+' : ''}{formatDA(t.amount, settings.currencySymbol)}
                        </span>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add Transaction Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
          <form
            onSubmit={handleAddTransaction}
            className="bg-[#1e293b] border border-[#334155] rounded-xl max-w-md w-full p-6 space-y-4 text-slate-100 shadow-2xl"
          >
            <h3 className="font-bold text-base text-slate-100">
              {language === 'ar' ? 'تسجيل حركة صندوق جديدة' : 'Nouveau Mouvement de Caisse'}
            </h3>

            <div>
              <label className="block text-xs font-bold mb-1 text-slate-300">
                {language === 'ar' ? 'نوع العملية' : "Type d'opération"}
              </label>
              <select
                value={type}
                onChange={(e) => setType(e.target.value as any)}
                className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
              >
                <option value="depense">{language === 'ar' ? '💸 مصاريف المحل (خروج سيولة)' : '💸 Dépense du Magasin (Sortie)'}</option>
                <option value="fond_caisses">{language === 'ar' ? '💵 إضافة رأس مال للصندوق (دخول سيولة)' : '💵 Fond de Caisse (Entrée)'}</option>
                <option value="retrait">{language === 'ar' ? '🏦 سحب أرباح أو سيولة (خروج)' : "🏦 Retrait d'espèces (Sortie)"}</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold mb-1 text-slate-300">
                {language === 'ar' ? 'الفئة' : 'Catégorie'}
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
              >
                <option value="Loyer">{language === 'ar' ? 'إيجار المحل' : 'Loyer Magasin'}</option>
                <option value="Électricité & Eau">{language === 'ar' ? 'كهرباء وماء (سونلغاز)' : 'Électricité & Eau (Sonelgaz)'}</option>
                <option value="Transport & Livraisons">{language === 'ar' ? 'النقل والتوصيل' : 'Transport & Livraisons'}</option>
                <option value="Salaires">{language === 'ar' ? 'الرواتب والمكافآت' : 'Salaires & Primes'}</option>
                <option value="Fournitures">{language === 'ar' ? 'لوازم وتغليف' : 'Fournitures de Bureau & Emballages'}</option>
                <option value="Fond de Caisse">{language === 'ar' ? 'رأس مال افتتاحي' : 'Fond de Caisse Initial'}</option>
                <option value="Divers">{language === 'ar' ? 'مصاريف عامة ونثريات' : 'Divers / Inattendu'}</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold mb-1 text-slate-300">
                {language === 'ar' ? `المبلغ (${settings.currencySymbol || 'DA'}) *` : `Montant (${settings.currencySymbol || 'DA'}) *`}
              </label>
              <input
                type="number"
                required
                min={1}
                value={amount}
                onChange={(e) => setAmount(Number(e.target.value))}
                className="w-full px-3 py-2 text-xs font-bold bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none font-mono"
                dir="ltr"
              />
            </div>

            <div>
              <label className="block text-xs font-bold mb-1 text-slate-300">
                {language === 'ar' ? 'البيان / الملاحظات' : 'Description / Motif'}
              </label>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder={language === 'ar' ? 'مثال: فاتورة كهرباء شهر فيفري' : 'ex: Facture électricité du mois'}
                className="w-full px-3 py-2 text-xs bg-[#0f172a] border border-[#334155] rounded-lg text-slate-100 focus:outline-none"
              />
            </div>

            <div className="pt-3 border-t border-[#334155] flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setIsModalOpen(false)}
                className="px-4 py-2 bg-[#0f172a] border border-[#334155] text-xs font-bold rounded-lg text-slate-300 hover:bg-[#334155] cursor-pointer"
              >
                {language === 'ar' ? 'إلغاء' : 'Annuler'}
              </button>
              <button
                type="submit"
                className="px-5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-lg cursor-pointer"
              >
                {language === 'ar' ? 'تأكيد وحفظ الحركة' : 'Valider Mouvement'}
              </button>
            </div>
          </form>
        </div>
      )}

    </div>
  );
};
