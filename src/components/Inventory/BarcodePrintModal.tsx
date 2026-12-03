import { Barcode, Printer, X } from 'lucide-react';
import React, { useState } from 'react';
import { generateBarcodeSVG } from '../../lib/barcode';
import { AutoPart, StoreSettings } from '../../types';
import { formatDA, isolateText } from '../../lib/format';
import { useLanguage } from '../../context/LanguageContext';

interface BarcodePrintModalProps {
  isOpen: boolean;
  onClose: () => void;
  part: AutoPart | null;
  settings: StoreSettings;
}

export const BarcodePrintModal: React.FC<BarcodePrintModalProps> = ({
  isOpen,
  onClose,
  part,
  settings,
}) => {
  const { language } = useLanguage();
  const [printCount, setPrintCount] = useState<number>(12);

  if (!isOpen || !part) return null;

  const handlePrintWindow = () => {
    window.print();
  };

  const svgBarcode = generateBarcodeSVG(part.barcode, 220, 65);
  const retailPrice = part.sellingPriceRetail || part.sellingPrice || 0;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/80 backdrop-blur-sm animate-fade-in overflow-y-auto">
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl max-w-3xl w-full my-8 overflow-hidden">
        
        {/* Modal Header */}
        <div className="p-5 bg-gradient-to-r from-slate-900 to-cyan-950 text-white flex items-center justify-between print:hidden">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-cyan-500/20 rounded-xl text-cyan-400">
              <Barcode className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-base">
                {language === 'ar' ? 'طباعة ملصقات الباركود' : 'Impression Planche Étiquettes Code-barres'}
              </h3>
              <p className="text-xs text-slate-300">
                {language === 'ar' ? 'توليد ملصقات الأسعار والباركود لقطع الغيار' : 'Générez des étiquettes autocollantes pour le magasin'}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 hover:bg-white/10 rounded-lg text-slate-300 hover:text-white transition-colors cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Settings Bar */}
        <div className="p-4 bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-4 print:hidden">
          <div className="flex items-center gap-3">
            <label className="text-xs font-bold text-slate-700 dark:text-slate-300">
              {language === 'ar' ? 'عدد الملصقات للطباعة :' : "Nombre d'étiquettes à imprimer :"}
            </label>
            <input
              type="number"
              min={1}
              max={60}
              value={printCount}
              onChange={(e) => setPrintCount(Math.min(60, Math.max(1, Number(e.target.value))))}
              className="w-20 px-3 py-1.5 text-xs font-bold bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-xl text-slate-900 dark:text-slate-100 focus:outline-none"
              dir="ltr"
            />
          </div>

          <button
            onClick={handlePrintWindow}
            className="flex items-center gap-2 px-5 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-xl shadow-md transition-all cursor-pointer"
          >
            <Printer className="w-4 h-4" />
            <span>{language === 'ar' ? 'طباعة الآن' : 'Imprimer la Planche'}</span>
          </button>
        </div>

        {/* Printable Grid Preview */}
        <div className="p-6 max-h-[65vh] overflow-y-auto">
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3 print:grid-cols-3 print:gap-2">
            {Array.from({ length: printCount }).map((_, index) => (
              <div
                key={index}
                className="p-3 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-xl text-center space-y-1 shadow-sm print:border-black print:text-black"
                dir="ltr"
              >
                <div className="font-extrabold text-[11px] text-slate-900 dark:text-slate-100 truncate print:text-black">
                  {settings.storeName}
                </div>

                <div className="font-bold text-[10px] text-slate-800 dark:text-slate-200 truncate print:text-black">
                  {part.name}
                </div>

                <div className="text-[10px] text-slate-500 font-mono font-semibold print:text-black" dir="ltr">
                  OEM: {part.referenceOEM}
                </div>

                {/* SVG Barcode Render */}
                <div
                  className="py-1 flex justify-center text-slate-900 dark:text-slate-100 print:text-black"
                  dangerouslySetInnerHTML={{ __html: svgBarcode }}
                />

                <div className="font-extrabold text-xs text-emerald-600 dark:text-emerald-400 print:text-black" dir="ltr">
                  {formatDA(retailPrice, settings.currencySymbol)}
                </div>
              </div>
            ))}
          </div>
        </div>

      </div>
    </div>
  );
};
