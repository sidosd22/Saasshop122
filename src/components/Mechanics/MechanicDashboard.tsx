import React, { useState, useMemo } from 'react';
import {
  Wrench,
  Car,
  Plus,
  Search,
  Filter,
  CheckCircle2,
  Clock,
  AlertTriangle,
  FileText,
  DollarSign,
  User,
  Phone,
  Calendar,
  Layers,
  Printer,
  ChevronRight,
  Sparkles,
  Trash2,
  Edit,
  X,
  Gauge,
  ShieldCheck,
  Check,
} from 'lucide-react';
import { WorkshopJobCard, JobCardStatus, WorkshopPartItem, AutoPart } from '../../types';
import { useLanguage } from '../../context/LanguageContext';
import { formatDA, formatNumber, formatPhoneNumber, isolateText } from '../../lib/format';

interface MechanicDashboardProps {
  jobCards: WorkshopJobCard[];
  stockParts: AutoPart[];
  onAddJobCard: (jobCard: WorkshopJobCard) => void;
  onUpdateJobCard: (jobCard: WorkshopJobCard) => void;
  onDeleteJobCard?: (id: string) => void;
  currencySymbol?: string;
  storeName?: string;
}

const STATUS_CONFIG: Record<
  JobCardStatus,
  { labelFr: string; labelAr: string; labelEn: string; color: string; bgColor: string; borderColor: string }
> = {
  recu: {
    labelFr: 'Reçu / En Attente',
    labelAr: 'مستلم / في الانتظار',
    labelEn: 'Received',
    color: 'text-slate-300',
    bgColor: 'bg-slate-800',
    borderColor: 'border-slate-700',
  },
  diagnostic: {
    labelFr: 'En Diagnostic',
    labelAr: 'قيد الفحص والتشخيص',
    labelEn: 'In Diagnostic',
    color: 'text-amber-400',
    bgColor: 'bg-amber-500/10',
    borderColor: 'border-amber-500/30',
  },
  attente_pieces: {
    labelFr: 'En Attente de Pièces',
    labelAr: 'في انتظار وصول القطع',
    labelEn: 'Waiting for Parts',
    color: 'text-rose-400',
    bgColor: 'bg-rose-500/10',
    borderColor: 'border-rose-500/30',
  },
  en_cours: {
    labelFr: 'Réparation en Cours',
    labelAr: 'قيد الصيانة والتركيب',
    labelEn: 'In Progress',
    color: 'text-blue-400',
    bgColor: 'bg-blue-500/10',
    borderColor: 'border-blue-500/30',
  },
  pret: {
    labelFr: 'Véhicule Prêt',
    labelAr: 'المركبة جاهزة للاستلام',
    labelEn: 'Ready for Delivery',
    color: 'text-emerald-400',
    bgColor: 'bg-emerald-500/10',
    borderColor: 'border-emerald-500/30',
  },
  livre: {
    labelFr: 'Livré & Clôturé',
    labelAr: 'تم التسليم والإقفال',
    labelEn: 'Delivered & Closed',
    color: 'text-teal-400',
    bgColor: 'bg-teal-500/10',
    borderColor: 'border-teal-500/30',
  },
  annule: {
    labelFr: 'Annulé',
    labelAr: 'ملغى',
    labelEn: 'Cancelled',
    color: 'text-red-400',
    bgColor: 'bg-red-500/10',
    borderColor: 'border-red-500/30',
  },
};

export const MechanicDashboard: React.FC<MechanicDashboardProps> = ({
  jobCards,
  stockParts,
  onAddJobCard,
  onUpdateJobCard,
  onDeleteJobCard,
  currencySymbol = 'DA',
  storeName = 'Garage Manager DZ',
}) => {
  const { language, isRTL } = useLanguage();
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [showNewJobModal, setShowNewJobModal] = useState(false);
  const [viewJobCard, setViewJobCard] = useState<WorkshopJobCard | null>(null);

  // Form State for creating/editing job card
  const [customerName, setCustomerName] = useState('');
  const [customerPhone, setCustomerPhone] = useState('');
  const [vehicleMake, setVehicleMake] = useState('Renault');
  const [vehicleModel, setVehicleModel] = useState('');
  const [vehicleYear, setVehicleYear] = useState<number>(2020);
  const [plateNumber, setPlateNumber] = useState('');
  const [mileageKm, setMileageKm] = useState<number>(100000);
  const [reportedIssue, setReportedIssue] = useState('');
  const [diagnosticNotes, setDiagnosticNotes] = useState('');
  const [assignedMechanicName, setAssignedMechanicName] = useState('');
  const [laborCost, setLaborCost] = useState<number>(3000);
  const [discount, setDiscount] = useState<number>(0);
  const [paidAmount, setPaidAmount] = useState<number>(0);
  const [warrantyDays, setWarrantyDays] = useState<number>(30);
  const [partsList, setPartsList] = useState<WorkshopPartItem[]>([]);

  // Add Part Helper State
  const [selectedStockPartId, setSelectedStockPartId] = useState('');
  const [customPartName, setCustomPartName] = useState('');
  const [customPartPrice, setCustomPartPrice] = useState<number>(0);
  const [customPartQty, setCustomPartQty] = useState<number>(1);
  const [customPartSource, setCustomPartSource] = useState<'magasin' | 'externe' | 'client'>('magasin');

  // Stats calculation
  const stats = useMemo(() => {
    const total = jobCards.length;
    const active = jobCards.filter((j) => ['recu', 'diagnostic', 'attente_pieces', 'en_cours'].includes(j.status)).length;
    const ready = jobCards.filter((j) => j.status === 'pret').length;
    const delivered = jobCards.filter((j) => j.status === 'livre').length;
    const totalRevenue = jobCards.reduce((acc, curr) => acc + curr.totalAmount, 0);
    const totalPaid = jobCards.reduce((acc, curr) => acc + curr.paidAmount, 0);
    const totalDue = jobCards.reduce((acc, curr) => acc + curr.dueAmount, 0);

    return { total, active, ready, delivered, totalRevenue, totalPaid, totalDue };
  }, [jobCards]);

  const filteredJobs = useMemo(() => {
    return jobCards.filter((job) => {
      const matchesSearch =
        job.jobNumber.toLowerCase().includes(searchTerm.toLowerCase()) ||
        job.customerName.toLowerCase().includes(searchTerm.toLowerCase()) ||
        job.customerPhone.includes(searchTerm) ||
        job.vehicleMake.toLowerCase().includes(searchTerm.toLowerCase()) ||
        job.vehicleModel.toLowerCase().includes(searchTerm.toLowerCase()) ||
        job.plateNumber.toLowerCase().includes(searchTerm.toLowerCase());

      const matchesStatus = statusFilter === 'all' || job.status === statusFilter;

      return matchesSearch && matchesStatus;
    });
  }, [jobCards, searchTerm, statusFilter]);

  const handleAddPartToJob = () => {
    if (selectedStockPartId) {
      const stockItem = stockParts.find((p) => p.id === selectedStockPartId);
      if (stockItem) {
        const unitPrice = stockItem.sellingPriceRetail || stockItem.sellingPrice || 0;
        setPartsList((prev) => [
          ...prev,
          {
            partId: stockItem.id,
            partName: stockItem.name,
            referenceOEM: stockItem.referenceOEM,
            quantity: customPartQty,
            unitPrice: unitPrice,
            totalPrice: unitPrice * customPartQty,
            source: 'magasin',
          },
        ]);
        setSelectedStockPartId('');
        setCustomPartQty(1);
        return;
      }
    }

    if (customPartName.trim()) {
      setPartsList((prev) => [
        ...prev,
        {
          partName: customPartName.trim(),
          quantity: customPartQty,
          unitPrice: customPartPrice,
          totalPrice: customPartPrice * customPartQty,
          source: customPartSource,
        },
      ]);
      setCustomPartName('');
      setCustomPartPrice(0);
      setCustomPartQty(1);
    }
  };

  const handleRemovePartFromJob = (index: number) => {
    setPartsList((prev) => prev.filter((_, i) => i !== index));
  };

  const calculatedPartsTotal = useMemo(() => {
    return partsList.reduce((acc, p) => acc + p.totalPrice, 0);
  }, [partsList]);

  const calculatedGrandTotal = useMemo(() => {
    return Math.max(0, calculatedPartsTotal + Number(laborCost || 0) - Number(discount || 0));
  }, [calculatedPartsTotal, laborCost, discount]);

  const handleCreateJobSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!customerName || !plateNumber) return;

    const partsTotal = calculatedPartsTotal;
    const totalAmount = calculatedGrandTotal;
    const dueAmount = Math.max(0, totalAmount - Number(paidAmount || 0));

    const newJob: WorkshopJobCard = {
      id: `job-${Date.now()}`,
      jobNumber: `REP-${new Date().getFullYear()}-${String(jobCards.length + 1).padStart(4, '0')}`,
      customerName,
      customerPhone,
      vehicleMake,
      vehicleModel,
      vehicleYear,
      plateNumber,
      mileageKm,
      reportedIssue,
      diagnosticNotes,
      assignedMechanicName: assignedMechanicName || 'Chef Atelier',
      parts: partsList,
      partsTotal,
      laborCost,
      discount,
      totalAmount,
      paidAmount,
      dueAmount,
      status: 'recu',
      receivedDate: new Date().toISOString(),
      warrantyDays,
    };

    onAddJobCard(newJob);
    setShowNewJobModal(false);

    // Reset Form
    setCustomerName('');
    setCustomerPhone('');
    setVehicleModel('');
    setPlateNumber('');
    setReportedIssue('');
    setDiagnosticNotes('');
    setPartsList([]);
    setLaborCost(3000);
    setDiscount(0);
    setPaidAmount(0);
  };

  const handleStatusChange = (job: WorkshopJobCard, newStatus: JobCardStatus) => {
    const updated = {
      ...job,
      status: newStatus,
      completedDate: newStatus === 'livre' ? new Date().toISOString() : job.completedDate,
    };
    onUpdateJobCard(updated);
    if (viewJobCard && viewJobCard.id === job.id) {
      setViewJobCard(updated);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-700/80 rounded-2xl p-6 shadow-xl relative overflow-hidden">
        <div className="absolute top-0 right-0 w-80 h-80 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none"></div>
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/20 border border-cyan-500/30 text-cyan-400 text-xs font-bold uppercase tracking-wider">
              <Gauge className="w-3.5 h-3.5" />
              <span>
                {language === 'ar'
                  ? 'إدارة ورشة الصيانة وأوامر الإصلاح'
                  : language === 'en'
                  ? 'Workshop & Diagnostic Job Cards'
                  : 'Gestion Atelier & Fiches de Réparation'}
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-black text-white tracking-tight">
              {language === 'ar'
                ? 'لوحة تحكم الورشة وتشخيص الأعطال'
                : language === 'en'
                ? 'Workshop Diagnostic & Repair Hub'
                : 'Ordres de Réparation & Suivi Atelier'}
            </h1>
            <p className="text-sm text-slate-300 max-w-2xl">
              {language === 'ar'
                ? 'إنشاء بطاقات دخول المركبات، متابعة تشخيص الأعطال، سحب قطع الغيار من المخزون، وحساب تكاليف اليد العاملة وطباعة الفاتورة.'
                : language === 'en'
                ? 'Create vehicle intake job cards, track electronic diagnostics, allocate stock parts, and calculate labor with printable invoices.'
                : 'Suivez la prise en charge des véhicules, l\'affectation des pièces en stock, la main d\'œuvre et l\'impression des fiches d\'atelier.'}
            </p>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <button
              onClick={() => setShowNewJobModal(true)}
              className="px-4 py-2.5 bg-cyan-600 hover:bg-cyan-500 text-white font-bold rounded-xl shadow-lg shadow-cyan-500/25 flex items-center gap-2 text-xs sm:text-sm transition-all cursor-pointer active:scale-95"
            >
              <Plus className="w-4 h-4" />
              <span>
                {language === 'ar'
                  ? 'أمر تصليح جديد (Fiche)'
                  : language === 'en'
                  ? 'New Repair Order'
                  : 'Nouvel Ordre de Réparation'}
              </span>
            </button>
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-sm flex items-center justify-between">
          <div>
            <div className="text-xs font-bold text-slate-400">
              {language === 'ar' ? 'المركبات قيد الصيانة' : 'Véhicules en Atelier'}
            </div>
            <div className="text-2xl font-black text-blue-400 mt-1">{stats.active}</div>
          </div>
          <div className="w-10 h-10 rounded-xl bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
            <Wrench className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-sm flex items-center justify-between">
          <div>
            <div className="text-xs font-bold text-slate-400">
              {language === 'ar' ? 'جاهزة للتسليم' : 'Prêts à Livrer'}
            </div>
            <div className="text-2xl font-black text-emerald-400 mt-1">{stats.ready}</div>
          </div>
          <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
            <CheckCircle2 className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-sm flex items-center justify-between">
          <div>
            <div className="text-xs font-bold text-slate-400">
              {language === 'ar' ? 'مداخيل الصيانة الإجمالية' : 'C.A Total Atelier'}
            </div>
            <div className="text-lg sm:text-xl font-black text-slate-100 mt-1">
              {formatDA(stats.totalRevenue, currencySymbol)}
            </div>
          </div>
          <div className="w-10 h-10 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
            <DollarSign className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-sm flex items-center justify-between">
          <div>
            <div className="text-xs font-bold text-slate-400">
              {language === 'ar' ? 'المستحقات المتبقية' : 'Reste à Recouvrer'}
            </div>
            <div className="text-lg sm:text-xl font-black text-amber-400 mt-1">
              {formatDA(stats.totalDue, currencySymbol)}
            </div>
          </div>
          <div className="w-10 h-10 rounded-xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-400">
            <Clock className="w-5 h-5" />
          </div>
        </div>
      </div>

      {/* Search & Filter bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-md space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <div className="md:col-span-8 relative">
            <Search className={`w-4 h-4 absolute ${isRTL ? 'right-3.5' : 'left-3.5'} top-3 text-slate-400`} />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder={
                language === 'ar'
                  ? 'بحث برقم الأمر (REP-2026-...)، اسم الزبون، رقم اللوحة (Matricule) أو موديل السيارة...'
                  : 'Rechercher par N° ordre, client, immatriculation ou véhicule...'
              }
              className={`w-full bg-slate-950 border border-slate-700 rounded-xl ${
                isRTL ? 'pr-10 pl-4' : 'pl-10 pr-4'
              } py-2.5 text-xs sm:text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-cyan-500`}
            />
          </div>

          <div className="md:col-span-4">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2.5 text-xs sm:text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-cyan-500 cursor-pointer"
            >
              <option value="all">
                {language === 'ar' ? '📋 جميع الحالات' : '📋 Tous les Statuts'}
              </option>
              {Object.entries(STATUS_CONFIG).map(([k, v]) => (
                <option key={k} value={k}>
                  {language === 'ar' ? v.labelAr : language === 'en' ? v.labelEn : v.labelFr}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Quick status tabs */}
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <button
            onClick={() => setStatusFilter('all')}
            className={`px-3 py-1.5 rounded-lg font-bold shrink-0 transition-colors cursor-pointer ${
              statusFilter === 'all'
                ? 'bg-cyan-600 text-white shadow-sm'
                : 'bg-slate-950 text-slate-400 hover:text-slate-200 border border-slate-800'
            }`}
          >
            {language === 'ar' ? 'الكل' : 'Tous'} ({jobCards.length})
          </button>
          {Object.entries(STATUS_CONFIG).map(([k, v]) => {
            const isSelected = statusFilter === k;
            const count = jobCards.filter((j) => j.status === k).length;
            return (
              <button
                key={k}
                onClick={() => setStatusFilter(isSelected ? 'all' : k)}
                className={`px-3 py-1.5 rounded-lg font-bold shrink-0 transition-colors flex items-center gap-1.5 cursor-pointer ${
                  isSelected
                    ? 'bg-cyan-600 text-white shadow-sm'
                    : 'bg-slate-950 text-slate-400 hover:text-slate-200 border border-slate-800'
                }`}
              >
                <span>{language === 'ar' ? v.labelAr : language === 'en' ? v.labelEn : v.labelFr}</span>
                <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-slate-800 font-mono">
                  {count}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Repair Orders List */}
      {filteredJobs.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-12 text-center space-y-3">
          <Car className="w-12 h-12 text-slate-600 mx-auto" />
          <h3 className="text-lg font-bold text-white">
            {language === 'ar' ? 'لا توجد أوامر تصليح مسجلة' : 'Aucun ordre de réparation trouvé'}
          </h3>
          <p className="text-xs text-slate-400 max-w-md mx-auto">
            {language === 'ar'
              ? 'قم بإنشاء بطاقة تصليح جديدة لاستقبال سيارة الزبون وتسجيل الفحص.'
              : 'Cliquez sur "Nouvel Ordre de Réparation" pour enregistrer un véhicule.'}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredJobs.map((job) => {
            const cfg = STATUS_CONFIG[job.status] || STATUS_CONFIG.recu;

            return (
              <div
                key={job.id}
                className="bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-2xl p-5 shadow-lg flex flex-col justify-between transition-all group"
              >
                <div className="space-y-3.5">
                  {/* Top card bar */}
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-black text-cyan-400 text-xs bg-cyan-500/10 border border-cyan-500/20 px-2 py-1 rounded-md">
                      {job.jobNumber}
                    </span>
                    <span
                      className={`text-[10px] font-bold px-2.5 py-1 rounded-full border ${cfg.bgColor} ${cfg.color} ${cfg.borderColor}`}
                    >
                      {language === 'ar' ? cfg.labelAr : language === 'en' ? cfg.labelEn : cfg.labelFr}
                    </span>
                  </div>

                  {/* Vehicle & Plate */}
                  <div>
                    <div className="flex items-center gap-2">
                      <Car className="w-4 h-4 text-slate-400" />
                      <h3 className="font-bold text-white text-base">
                        {job.vehicleMake} {job.vehicleModel}
                        {job.vehicleYear ? ` (${job.vehicleYear})` : ''}
                      </h3>
                    </div>
                    <div className="flex items-center gap-2 mt-1">
                      <span
                        dir="ltr"
                        className="bg-slate-950 border border-slate-700 text-slate-200 font-mono font-extrabold text-xs px-2 py-0.5 rounded"
                      >
                        {job.plateNumber}
                      </span>
                      {job.mileageKm && (
                        <span className="text-[11px] text-slate-400">
                          {formatNumber(job.mileageKm)} km
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Customer Info */}
                  <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-2.5 text-xs space-y-1">
                    <div className="flex items-center justify-between text-slate-300">
                      <span className="font-bold">{job.customerName}</span>
                      <span dir="ltr" className="text-slate-400 text-[11px]">
                        {formatPhoneNumber(job.customerPhone)}
                      </span>
                    </div>
                    {job.reportedIssue && (
                      <p className="text-[11px] text-amber-300/90 line-clamp-2">
                        ⚠️ {job.reportedIssue}
                      </p>
                    )}
                  </div>

                  {/* Financial Mini Summary */}
                  <div className="flex items-center justify-between pt-2 border-t border-slate-800 text-xs">
                    <div>
                      <span className="text-[10px] text-slate-400 block">
                        {language === 'ar' ? 'المبلغ الإجمالي' : 'Total TTC'}
                      </span>
                      <span className="font-black text-slate-100 font-mono">
                        {formatDA(job.totalAmount, currencySymbol)}
                      </span>
                    </div>
                    <div className="text-right">
                      <span className="text-[10px] text-slate-400 block">
                        {language === 'ar' ? 'المتبقي' : 'Reste Dû'}
                      </span>
                      <span
                        className={`font-black font-mono ${
                          job.dueAmount > 0 ? 'text-amber-400' : 'text-emerald-400'
                        }`}
                      >
                        {formatDA(job.dueAmount, currencySymbol)}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Status selector & View details */}
                <div className="mt-4 pt-3 border-t border-slate-800 flex items-center justify-between gap-2">
                  <select
                    value={job.status}
                    onChange={(e) => handleStatusChange(job, e.target.value as JobCardStatus)}
                    className="bg-slate-950 border border-slate-700 text-slate-200 text-xs rounded-lg px-2 py-1.5 focus:outline-none focus:ring-1 focus:ring-cyan-500 cursor-pointer max-w-[140px]"
                  >
                    {Object.entries(STATUS_CONFIG).map(([k, v]) => (
                      <option key={k} value={k}>
                        {language === 'ar' ? v.labelAr : v.labelFr}
                      </option>
                    ))}
                  </select>

                  <button
                    onClick={() => setViewJobCard(job)}
                    className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-cyan-400 hover:text-cyan-300 text-xs font-bold rounded-lg transition-colors flex items-center gap-1 cursor-pointer"
                  >
                    <FileText className="w-3.5 h-3.5" />
                    <span>{language === 'ar' ? 'التفاصيل والطباعة' : 'Fiche & Print'}</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* View / Print Job Card Modal */}
      {viewJobCard && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-2xl p-6 shadow-2xl space-y-5 my-8">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2.5">
                <div className="w-10 h-10 rounded-xl bg-cyan-600/20 border border-cyan-500/30 flex items-center justify-center text-cyan-400 font-bold">
                  <FileText className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-bold text-white text-base flex items-center gap-2">
                    <span>{language === 'ar' ? 'بطاقة أمر الصيانة والفحص' : 'Ordre de Réparation & Fiche d\'Atelier'}</span>
                    <span className="text-cyan-400 font-mono">#{viewJobCard.jobNumber}</span>
                  </h3>
                  <p className="text-xs text-slate-400">{storeName}</p>
                </div>
              </div>
              <button
                onClick={() => setViewJobCard(null)}
                className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Printable Preview Container */}
            <div className="bg-slate-950 border border-slate-800 rounded-xl p-5 space-y-4 text-xs text-slate-300">
              {/* Vehicle & Customer Top Box */}
              <div className="grid grid-cols-2 gap-4 pb-3 border-b border-slate-800">
                <div>
                  <div className="text-slate-400 text-[11px] font-bold uppercase">
                    {language === 'ar' ? 'بيانات الزبون' : 'Client :'}
                  </div>
                  <div className="font-bold text-white text-sm mt-0.5">{viewJobCard.customerName}</div>
                  <div dir="ltr" className="text-slate-300 text-xs">
                    {formatPhoneNumber(viewJobCard.customerPhone)}
                  </div>
                </div>

                <div>
                  <div className="text-slate-400 text-[11px] font-bold uppercase">
                    {language === 'ar' ? 'بيانات المركبة' : 'Véhicule :'}
                  </div>
                  <div className="font-bold text-white text-sm mt-0.5">
                    {viewJobCard.vehicleMake} {viewJobCard.vehicleModel} ({viewJobCard.vehicleYear})
                  </div>
                  <div className="font-mono text-cyan-400 font-extrabold text-xs">
                    Matricule : {viewJobCard.plateNumber} | {viewJobCard.mileageKm || 0} km
                  </div>
                </div>
              </div>

              {/* Diagnostic Notes */}
              <div className="space-y-1">
                <div className="text-slate-400 font-bold text-[11px]">
                  {language === 'ar' ? 'العطل المشخص وملاحظات الورشة :' : 'Diagnostic & Constat d\'Atelier :'}
                </div>
                <div className="bg-slate-900 p-2.5 rounded-lg border border-slate-800 text-slate-200">
                  {viewJobCard.diagnosticNotes || viewJobCard.reportedIssue || 'Entretien & Réparation Générale'}
                </div>
              </div>

              {/* Parts Installed Table */}
              <div className="space-y-1.5">
                <div className="text-slate-400 font-bold text-[11px]">
                  {language === 'ar' ? 'قطع الغيار المستبدلة :' : 'Pièces et Fournitures Utilisées :'}
                </div>
                {viewJobCard.parts.length === 0 ? (
                  <div className="text-slate-500 italic p-2 bg-slate-900 rounded-lg">
                    {language === 'ar' ? 'لم يتم استهلاك قطع غيار مسجلة' : 'Aucune pièce détachée spécifique'}
                  </div>
                ) : (
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-400 text-[11px]">
                        <th className="py-1">{language === 'ar' ? 'القطعة' : 'Désignation'}</th>
                        <th className="py-1 text-center">{language === 'ar' ? 'الكمية' : 'Qté'}</th>
                        <th className="py-1 text-right">{language === 'ar' ? 'السعر' : 'Prix Unitaire'}</th>
                        <th className="py-1 text-right">{language === 'ar' ? 'المجموع' : 'Total'}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {viewJobCard.parts.map((p, idx) => (
                        <tr key={idx}>
                          <td className="py-1.5 text-slate-200">{p.partName}</td>
                          <td className="py-1.5 text-center font-mono">{p.quantity}</td>
                          <td className="py-1.5 text-right font-mono">{formatDA(p.unitPrice, currencySymbol)}</td>
                          <td className="py-1.5 text-right font-mono font-bold text-slate-100">
                            {formatDA(p.totalPrice, currencySymbol)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>

              {/* Financial Calculation breakdown */}
              <div className="bg-slate-900 p-3 rounded-xl border border-slate-800 space-y-1.5">
                <div className="flex justify-between text-slate-400">
                  <span>{language === 'ar' ? 'مجموع قطع الغيار' : 'Total Pièces :'}</span>
                  <span className="font-mono">{formatDA(viewJobCard.partsTotal, currencySymbol)}</span>
                </div>
                <div className="flex justify-between text-slate-400">
                  <span>{language === 'ar' ? 'تكلفة اليد العاملة (Main d\'œuvre)' : 'Main d\'œuvre & Prestation :'}</span>
                  <span className="font-mono">{formatDA(viewJobCard.laborCost, currencySymbol)}</span>
                </div>
                {viewJobCard.discount > 0 && (
                  <div className="flex justify-between text-rose-400">
                    <span>{language === 'ar' ? 'التخفيض' : 'Remise Accordée :'}</span>
                    <span className="font-mono">- {formatDA(viewJobCard.discount, currencySymbol)}</span>
                  </div>
                )}
                <div className="flex justify-between text-white font-black text-sm pt-1 border-t border-slate-800">
                  <span>{language === 'ar' ? 'المبلغ الإجمالي النهائي' : 'Total Net à Payer :'}</span>
                  <span className="font-mono text-cyan-400">{formatDA(viewJobCard.totalAmount, currencySymbol)}</span>
                </div>
                <div className="flex justify-between text-xs pt-1">
                  <span className="text-emerald-400">
                    {language === 'ar' ? 'المدفوع :' : 'Payé :'} {formatDA(viewJobCard.paidAmount, currencySymbol)}
                  </span>
                  <span className={viewJobCard.dueAmount > 0 ? 'text-amber-400 font-bold' : 'text-slate-400'}>
                    {language === 'ar' ? 'المتبقي :' : 'Reste Dû :'} {formatDA(viewJobCard.dueAmount, currencySymbol)}
                  </span>
                </div>
              </div>
            </div>

            {/* Action Bar */}
            <div className="flex items-center justify-between pt-2">
              <button
                type="button"
                onClick={() => setViewJobCard(null)}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl text-xs"
              >
                {language === 'ar' ? 'إغلاق' : 'Fermer'}
              </button>

              <button
                type="button"
                onClick={() => window.print()}
                className="px-5 py-2 bg-cyan-600 hover:bg-cyan-500 text-white font-bold rounded-xl shadow-lg shadow-cyan-500/25 flex items-center gap-2 text-xs cursor-pointer"
              >
                <Printer className="w-4 h-4" />
                <span>{language === 'ar' ? 'طباعة بطاقة الورشة' : 'Imprimer la Fiche'}</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create New Job Card Modal */}
      {showNewJobModal && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-2xl p-6 shadow-2xl space-y-4 my-8 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2.5">
                <div className="w-10 h-10 rounded-xl bg-cyan-600/20 border border-cyan-500/30 flex items-center justify-center text-cyan-400 font-bold">
                  <Car className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-bold text-white text-base">
                    {language === 'ar' ? 'استقبال سيارة وتسجيل أمر تصليح' : 'Nouvel Ordre de Réparation Atelier'}
                  </h3>
                  <p className="text-xs text-slate-400">
                    {language === 'ar' ? 'إدراج بيانات الزبون، العطل، وقطع الغيار' : 'Enregistrement de la prise en charge véhicule'}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setShowNewJobModal(false)}
                className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateJobSubmit} className="space-y-4 text-xs">
              {/* Customer Info */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'اسم الزبون *' : 'Nom du Client *'}
                  </label>
                  <input
                    type="text"
                    required
                    value={customerName}
                    onChange={(e) => setCustomerName(e.target.value)}
                    placeholder="ex: Mohamed Amine"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'رقم الهاتف *' : 'Téléphone *'}
                  </label>
                  <input
                    type="text"
                    required
                    value={customerPhone}
                    onChange={(e) => setCustomerPhone(e.target.value)}
                    placeholder="0550 12 34 56"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>
              </div>

              {/* Vehicle Info */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'الماركة *' : 'Marque *'}
                  </label>
                  <input
                    type="text"
                    required
                    value={vehicleMake}
                    onChange={(e) => setVehicleMake(e.target.value)}
                    placeholder="ex: Renault, Volkswagen, Toyota"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'الموديل / المحرك' : 'Modèle / Moteur'}
                  </label>
                  <input
                    type="text"
                    value={vehicleModel}
                    onChange={(e) => setVehicleModel(e.target.value)}
                    placeholder="ex: Symbol 1.2, Golf 7 TDI"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'رقم اللوحة (Matricule) *' : 'Immatriculation (Matricule) *'}
                  </label>
                  <input
                    type="text"
                    required
                    value={plateNumber}
                    onChange={(e) => setPlateNumber(e.target.value)}
                    placeholder="ex: 01234-116-16"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500 font-mono"
                  />
                </div>
              </div>

              {/* Mileage and Issue */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'العداد (Km)' : 'Kilométrage'}
                  </label>
                  <input
                    type="number"
                    value={mileageKm}
                    onChange={(e) => setMileageKm(Number(e.target.value))}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500 font-mono"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'العطل المصرح به من الزبون' : 'Motif / Bruit Signalé'}
                  </label>
                  <input
                    type="text"
                    value={reportedIssue}
                    onChange={(e) => setReportedIssue(e.target.value)}
                    placeholder="ex: Claquement au freinage, voyant moteur..."
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500"
                  />
                </div>
              </div>

              {/* Diagnostic Notes */}
              <div>
                <label className="block text-slate-300 font-bold mb-1">
                  {language === 'ar' ? 'ملاحظات الفحص والتشخيص' : 'Constat Diagnostic de l\'Atelier'}
                </label>
                <textarea
                  rows={2}
                  value={diagnosticNotes}
                  onChange={(e) => setDiagnosticNotes(e.target.value)}
                  placeholder="ex: Remplacement plaquettes et vidange moteur à effectuer..."
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500"
                />
              </div>

              {/* Add Parts Section */}
              <div className="bg-slate-950 p-3.5 rounded-xl border border-slate-800 space-y-3">
                <div className="font-bold text-slate-300 flex items-center justify-between">
                  <span>{language === 'ar' ? 'إضافة قطع غيار للطلب' : 'Pièces Recommandées :'}</span>
                  <span className="text-cyan-400 font-mono font-bold">
                    {formatDA(calculatedPartsTotal, currencySymbol)}
                  </span>
                </div>

                {/* Stock Selector */}
                <div className="grid grid-cols-1 sm:grid-cols-12 gap-2">
                  <div className="sm:col-span-7">
                    <select
                      value={selectedStockPartId}
                      onChange={(e) => setSelectedStockPartId(e.target.value)}
                      className="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-200 text-xs focus:outline-none"
                    >
                      <option value="">
                        {language === 'ar' ? '📦 اختر من مخزون المحل...' : '📦 Sélectionner une pièce du stock...'}
                      </option>
                      {stockParts.map((part) => (
                        <option key={part.id} value={part.id}>
                          {part.name} - {formatDA(part.sellingPriceRetail || part.sellingPrice, currencySymbol)} ({part.stockQuantity} en stock)
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="sm:col-span-3">
                    <input
                      type="number"
                      min={1}
                      value={customPartQty}
                      onChange={(e) => setCustomPartQty(Number(e.target.value))}
                      placeholder="Qté"
                      className="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-200 text-xs text-center font-mono"
                    />
                  </div>

                  <div className="sm:col-span-2">
                    <button
                      type="button"
                      onClick={handleAddPartToJob}
                      className="w-full py-1.5 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-lg transition-colors cursor-pointer"
                    >
                      {language === 'ar' ? 'إضافة' : 'Ajouter'}
                    </button>
                  </div>
                </div>

                {/* Parts Selected Table */}
                {partsList.length > 0 && (
                  <div className="space-y-1 max-h-32 overflow-y-auto">
                    {partsList.map((p, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between bg-slate-900 p-2 rounded-lg border border-slate-800 text-xs"
                      >
                        <span className="text-slate-200 font-medium">
                          {p.partName} <span className="text-slate-400 font-mono">(x{p.quantity})</span>
                        </span>
                        <div className="flex items-center gap-3">
                          <span className="font-mono font-bold text-slate-100">
                            {formatDA(p.totalPrice, currencySymbol)}
                          </span>
                          <button
                            type="button"
                            onClick={() => handleRemovePartFromJob(idx)}
                            className="text-red-400 hover:text-red-300 p-0.5"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Labor, Discount, Paid */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'اليد العاملة (DA) *' : 'Main d\'œuvre (DA) *'}
                  </label>
                  <input
                    type="number"
                    value={laborCost}
                    onChange={(e) => setLaborCost(Number(e.target.value))}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500 font-mono font-bold"
                  />
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'التخفيض (DA)' : 'Remise (DA)'}
                  </label>
                  <input
                    type="number"
                    value={discount}
                    onChange={(e) => setDiscount(Number(e.target.value))}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'المسبق المدفوع (DA)' : 'Acompte Payé (DA)'}
                  </label>
                  <input
                    type="number"
                    value={paidAmount}
                    onChange={(e) => setPaidAmount(Number(e.target.value))}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-cyan-500 font-mono text-emerald-400 font-bold"
                  />
                </div>
              </div>

              {/* Total Calculation Preview */}
              <div className="bg-slate-950 p-3 rounded-xl border border-slate-800 flex items-center justify-between text-xs">
                <span className="font-bold text-slate-300">
                  {language === 'ar' ? 'المجموع الصافي :' : 'Total TTC Réparation :'}
                </span>
                <span className="text-base font-black text-cyan-400 font-mono">
                  {formatDA(calculatedGrandTotal, currencySymbol)}
                </span>
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowNewJobModal(false)}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl"
                >
                  {language === 'ar' ? 'إلغاء' : 'Annuler'}
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 bg-cyan-600 hover:bg-cyan-500 text-white font-bold rounded-xl shadow-lg shadow-cyan-500/25 cursor-pointer"
                >
                  {language === 'ar' ? 'إنشاء بطاقة الأمر' : 'Enregistrer l\'Ordre'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
