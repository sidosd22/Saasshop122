import React, { useState, useMemo } from 'react';
import {
  Wrench,
  Search,
  MapPin,
  Phone,
  MessageSquare,
  Star,
  ShieldCheck,
  Clock,
  Plus,
  Car,
  Filter,
  CheckCircle2,
  ExternalLink,
  ChevronRight,
  Sparkles,
  Info,
  X,
} from 'lucide-react';
import { Mechanic, MechanicSpecialty } from '../../types';
import { ALGERIAN_WILAYAS, formatWilayaLabel } from '../../data/wilayas';
import { useLanguage } from '../../context/LanguageContext';
import { formatPhoneNumber, formatDA, isolateText } from '../../lib/format';

interface MechanicsDirectoryProps {
  mechanics: Mechanic[];
  onAddMechanic: (mechanic: Mechanic) => void;
  onUpdateMechanic?: (mechanic: Mechanic) => void;
  currencySymbol?: string;
}

const SPECIALTY_OPTIONS: { id: MechanicSpecialty; labelFr: string; labelAr: string; labelEn: string; iconColor: string }[] = [
  { id: 'mecanique_generale', labelFr: 'Mécanique Générale', labelAr: 'ميكانيك عام', labelEn: 'General Mechanics', iconColor: 'text-blue-400 bg-blue-500/10' },
  { id: 'electricite_scanner', labelFr: 'Scanner & Électricité Auto', labelAr: 'سكانير وكهرباء السيارات', labelEn: 'Auto Scanner & Electrical', iconColor: 'text-amber-400 bg-amber-500/10' },
  { id: 'climatisation', labelFr: 'Climatisation Auto', labelAr: 'تكييف السيارات', labelEn: 'Auto AC & Climate', iconColor: 'text-cyan-400 bg-cyan-500/10' },
  { id: 'boite_automatique', labelFr: 'Boîte Automatique (BVA)', labelAr: 'علبة السرعات الأوتوماتيكية', labelEn: 'Automatic Gearbox', iconColor: 'text-purple-400 bg-purple-500/10' },
  { id: 'freinage_suspension', labelFr: 'Freinage & Suspension', labelAr: 'الفرامل ونظام التعليق', labelEn: 'Brakes & Suspension', iconColor: 'text-rose-400 bg-rose-500/10' },
  { id: 'injection_diesel', labelFr: 'Injection Diesel & Essence', labelAr: 'نظام الحقن والديزل', labelEn: 'Injection & Diesel', iconColor: 'text-emerald-400 bg-emerald-500/10' },
  { id: 'tolerie_peinture', labelFr: 'Tôlerie & Peinture au Four', labelAr: 'الطلاء وهيكل السيارات', labelEn: 'Bodywork & Paint', iconColor: 'text-orange-400 bg-orange-500/10' },
  { id: 'vidange_express', labelFr: 'Vidange & Entretien Express', labelAr: 'تغيير الزيت والصيانة السريعة', labelEn: 'Oil Change & Quick Service', iconColor: 'text-teal-400 bg-teal-500/10' },
];

export const MechanicsDirectory: React.FC<MechanicsDirectoryProps> = ({
  mechanics,
  onAddMechanic,
  currencySymbol = 'DA',
}) => {
  const { language, isRTL } = useLanguage();
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedWilaya, setSelectedWilaya] = useState<string>('all');
  const [selectedSpecialty, setSelectedSpecialty] = useState<string>('all');
  const [showAddModal, setShowAddModal] = useState(false);
  const [selectedMechanic, setSelectedMechanic] = useState<Mechanic | null>(null);

  // Form State
  const [formData, setFormData] = useState<Partial<Mechanic>>({
    workshopName: '',
    ownerName: '',
    phone: '',
    whatsapp: '',
    wilayaCode: '16',
    commune: '',
    address: '',
    specialties: ['mecanique_generale'],
    supportedBrands: [],
    workingHours: '08:00 - 18:00',
    description: '',
    isVerifiedPartner: true,
    isOpenNow: true,
  });

  const [brandInput, setBrandInput] = useState('');

  const filteredMechanics = useMemo(() => {
    return mechanics.filter((m) => {
      const matchSearch =
        m.workshopName.toLowerCase().includes(searchTerm.toLowerCase()) ||
        m.ownerName.toLowerCase().includes(searchTerm.toLowerCase()) ||
        m.commune.toLowerCase().includes(searchTerm.toLowerCase()) ||
        m.address.toLowerCase().includes(searchTerm.toLowerCase()) ||
        (m.supportedBrands && m.supportedBrands.some((b) => b.toLowerCase().includes(searchTerm.toLowerCase())));

      const matchWilaya = selectedWilaya === 'all' || m.wilayaCode === selectedWilaya;
      const matchSpecialty = selectedSpecialty === 'all' || m.specialties.includes(selectedSpecialty as MechanicSpecialty);

      return matchSearch && matchWilaya && matchSpecialty;
    });
  }, [mechanics, searchTerm, selectedWilaya, selectedSpecialty]);

  const handleCreateMechanic = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.workshopName || !formData.phone || !formData.wilayaCode) return;

    const selectedW = ALGERIAN_WILAYAS.find((w) => w.code === formData.wilayaCode);

    const newMechanic: Mechanic = {
      id: `mec-${Date.now()}`,
      workshopName: formData.workshopName || '',
      ownerName: formData.ownerName || '',
      phone: formData.phone || '',
      whatsapp: formData.whatsapp || formData.phone?.replace(/[^0-9]/g, '') || '',
      wilayaCode: formData.wilayaCode || '16',
      wilayaName: selectedW ? (language === 'ar' ? selectedW.nameAr : selectedW.nameFr) : 'Alger',
      commune: formData.commune || '',
      address: formData.address || '',
      specialties: formData.specialties && formData.specialties.length > 0 ? formData.specialties : ['mecanique_generale'],
      supportedBrands: formData.supportedBrands || ['Toutes Marques'],
      rating: 5.0,
      reviewCount: 1,
      isVerifiedPartner: true,
      isOpenNow: true,
      workingHours: formData.workingHours || '08:00 - 18:00',
      description: formData.description || '',
      createdAt: new Date().toISOString(),
    };

    onAddMechanic(newMechanic);
    setShowAddModal(false);
    setFormData({
      workshopName: '',
      ownerName: '',
      phone: '',
      whatsapp: '',
      wilayaCode: '16',
      commune: '',
      address: '',
      specialties: ['mecanique_generale'],
      supportedBrands: [],
      workingHours: '08:00 - 18:00',
      description: '',
      isVerifiedPartner: true,
      isOpenNow: true,
    });
  };

  const getSpecialtyLabel = (specId: MechanicSpecialty) => {
    const spec = SPECIALTY_OPTIONS.find((s) => s.id === specId);
    if (!spec) return specId;
    if (language === 'ar') return spec.labelAr;
    if (language === 'en') return spec.labelEn;
    return spec.labelFr;
  };

  return (
    <div className="space-y-6">
      {/* Top Banner & Header */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-indigo-950 border border-slate-700/80 rounded-2xl p-6 shadow-xl relative overflow-hidden">
        <div className="absolute top-0 right-0 w-96 h-96 bg-blue-500/10 rounded-full blur-3xl pointer-events-none"></div>
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/20 border border-blue-500/30 text-blue-400 text-xs font-bold uppercase tracking-wider">
              <Wrench className="w-3.5 h-3.5" />
              <span>
                {language === 'ar'
                  ? 'شبكة الميكانيكيين وورشات الصيانة المعتمدة'
                  : language === 'en'
                  ? 'Certified Mechanics & Auto Workshop Network'
                  : 'Réseau Garages & Mécaniciens Partenaires'}
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-black text-white tracking-tight">
              {language === 'ar'
                ? 'دليل الميكانيكيين ومراكز الفحص عبر 58 ولاية'
                : language === 'en'
                ? 'Mechanics & Diagnostic Directory (58 Wilayas)'
                : 'Annuaire National des Mécaniciens & Ateliers Auto'}
            </h1>
            <p className="text-sm text-slate-300 max-w-2xl">
              {language === 'ar'
                ? 'تواصل مباشر مع أفضل الحرفيين والورشات لصيانة وتركيب قطع الغيار عبر كافة ربوع الجزائر مع التحقق من الهوية والخبرة.'
                : language === 'en'
                ? 'Direct connection to verified mechanics and certified auto repair shops across all 58 Algerian wilayas.'
                : 'Trouvez et contactez directement les meilleurs garages et ateliers mécaniques partenaires pour la pose et la réparation.'}
            </p>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <button
              onClick={() => setShowAddModal(true)}
              className="px-4 py-2.5 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-xl shadow-lg shadow-blue-500/25 flex items-center gap-2 text-xs sm:text-sm transition-all cursor-pointer active:scale-95"
            >
              <Plus className="w-4 h-4" />
              <span>
                {language === 'ar'
                  ? 'إضافة ورشة / ميكانيكي'
                  : language === 'en'
                  ? 'Register Workshop'
                  : 'Ajouter un Atelier / Mécanicien'}
              </span>
            </button>
          </div>
        </div>
      </div>

      {/* Filters and Search Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-md space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          {/* Search Input */}
          <div className="md:col-span-6 relative">
            <Search className={`w-4 h-4 absolute ${isRTL ? 'right-3.5' : 'left-3.5'} top-3 text-slate-400`} />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder={
                language === 'ar'
                  ? 'بحث بالاسم، البلدية، الماركة (Symbol, Golf, Toyota...) أو العنوان...'
                  : language === 'en'
                  ? 'Search by name, commune, car brand or address...'
                  : 'Rechercher par nom, commune, marque de véhicule ou adresse...'
              }
              className={`w-full bg-slate-950 border border-slate-700 rounded-xl ${
                isRTL ? 'pr-10 pl-4' : 'pl-10 pr-4'
              } py-2.5 text-xs sm:text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500`}
            />
          </div>

          {/* Wilaya Filter (58 Wilayas) */}
          <div className="md:col-span-3">
            <div className="relative">
              <MapPin className={`w-4 h-4 absolute ${isRTL ? 'right-3' : 'left-3'} top-3 text-slate-400 pointer-events-none`} />
              <select
                value={selectedWilaya}
                onChange={(e) => setSelectedWilaya(e.target.value)}
                className={`w-full bg-slate-950 border border-slate-700 rounded-xl ${
                  isRTL ? 'pr-9 pl-3' : 'pl-9 pr-3'
                } py-2.5 text-xs sm:text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer`}
              >
                <option value="all">
                  {language === 'ar' ? '📍 جميع الولايات (58 ولاية)' : language === 'en' ? '📍 All 58 Wilayas' : '📍 Toutes les Wilayas (58)'}
                </option>
                {ALGERIAN_WILAYAS.map((w) => (
                  <option key={w.code} value={w.code}>
                    {formatWilayaLabel(w, language)} ({w.region})
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Specialty Filter */}
          <div className="md:col-span-3">
            <div className="relative">
              <Filter className={`w-4 h-4 absolute ${isRTL ? 'right-3' : 'left-3'} top-3 text-slate-400 pointer-events-none`} />
              <select
                value={selectedSpecialty}
                onChange={(e) => setSelectedSpecialty(e.target.value)}
                className={`w-full bg-slate-950 border border-slate-700 rounded-xl ${
                  isRTL ? 'pr-9 pl-3' : 'pl-9 pr-3'
                } py-2.5 text-xs sm:text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer`}
              >
                <option value="all">
                  {language === 'ar' ? '🔧 جميع التخصصات' : language === 'en' ? '🔧 All Specialties' : '🔧 Toutes les Spécialités'}
                </option>
                {SPECIALTY_OPTIONS.map((spec) => (
                  <option key={spec.id} value={spec.id}>
                    {language === 'ar' ? spec.labelAr : language === 'en' ? spec.labelEn : spec.labelFr}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Quick specialty tags */}
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <button
            onClick={() => setSelectedSpecialty('all')}
            className={`px-3 py-1.5 rounded-lg font-bold shrink-0 transition-colors cursor-pointer ${
              selectedSpecialty === 'all'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'bg-slate-950 text-slate-400 hover:text-slate-200 border border-slate-800'
            }`}
          >
            {language === 'ar' ? 'الكل' : language === 'en' ? 'All' : 'Tous'} ({mechanics.length})
          </button>
          {SPECIALTY_OPTIONS.map((spec) => {
            const isSelected = selectedSpecialty === spec.id;
            return (
              <button
                key={spec.id}
                onClick={() => setSelectedSpecialty(isSelected ? 'all' : spec.id)}
                className={`px-3 py-1.5 rounded-lg font-bold shrink-0 transition-colors flex items-center gap-1.5 cursor-pointer ${
                  isSelected
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'bg-slate-950 text-slate-400 hover:text-slate-200 border border-slate-800'
                }`}
              >
                <span>{language === 'ar' ? spec.labelAr : language === 'en' ? spec.labelEn : spec.labelFr}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Mechanics Grid */}
      {filteredMechanics.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-12 text-center space-y-3">
          <Wrench className="w-12 h-12 text-slate-600 mx-auto" />
          <h3 className="text-lg font-bold text-white">
            {language === 'ar' ? 'لا يوجد ميكانيكيون يطابقون خيارات البحث' : 'Aucun atelier trouvé pour cette recherche'}
          </h3>
          <p className="text-xs text-slate-400 max-w-md mx-auto">
            {language === 'ar'
              ? 'يرجى تجربة تغيير الولاية أو التخصص، أو قم بإضافة ورشة جديدة مباشرة.'
              : 'Essayez de modifier votre filtre de wilaya ou ajoutez un nouveau mécanicien partenaire.'}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredMechanics.map((mechanic) => {
            const wilayaObj = ALGERIAN_WILAYAS.find((w) => w.code === mechanic.wilayaCode);
            const wilayaLabel = wilayaObj
              ? `${wilayaObj.code} - ${language === 'ar' ? wilayaObj.nameAr : wilayaObj.nameFr}`
              : mechanic.wilayaName;

            return (
              <div
                key={mechanic.id}
                className="bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-2xl p-5 shadow-lg flex flex-col justify-between transition-all group hover:shadow-blue-900/10"
              >
                <div className="space-y-4">
                  {/* Top card header */}
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-600 to-indigo-700 flex items-center justify-center text-white font-extrabold text-lg shadow-md shadow-blue-600/20 shrink-0">
                        <Wrench className="w-6 h-6" />
                      </div>
                      <div>
                        <h3 className="font-bold text-white text-base group-hover:text-blue-400 transition-colors leading-tight">
                          {mechanic.workshopName}
                        </h3>
                        <p className="text-xs text-slate-400 font-medium mt-0.5 flex items-center gap-1.5">
                          <span>{mechanic.ownerName}</span>
                          {mechanic.isVerifiedPartner && (
                            <span className="inline-flex items-center gap-0.5 text-[10px] bg-blue-500/15 text-blue-400 border border-blue-500/30 px-1.5 py-0.2 rounded font-semibold">
                              <ShieldCheck className="w-3 h-3" />
                              <span>{language === 'ar' ? 'معتمد' : 'Vérifié'}</span>
                            </span>
                          )}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-1 bg-amber-500/10 border border-amber-500/20 px-2 py-1 rounded-lg text-amber-400 text-xs font-bold">
                      <Star className="w-3.5 h-3.5 fill-amber-400" />
                      <span>{mechanic.rating.toFixed(1)}</span>
                    </div>
                  </div>

                  {/* Location & Contact Info */}
                  <div className="bg-slate-950/70 border border-slate-800/80 rounded-xl p-3 space-y-1.5 text-xs text-slate-300">
                    <div className="flex items-center gap-2 text-slate-300">
                      <MapPin className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                      <span className="font-semibold">{wilayaLabel}</span>
                      {mechanic.commune && <span className="text-slate-400">({mechanic.commune})</span>}
                    </div>
                    <p className="text-[11px] text-slate-400 line-clamp-1">{mechanic.address}</p>

                    <div className="flex items-center justify-between pt-1 border-t border-slate-800 text-[11px]">
                      <div className="flex items-center gap-1 text-slate-400">
                        <Clock className="w-3 h-3 text-cyan-400" />
                        <span>{mechanic.workingHours || '08:00 - 18:00'}</span>
                      </div>
                      <span className="text-emerald-400 font-bold flex items-center gap-1">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
                        <span>{language === 'ar' ? 'مفتوح الآن' : 'Ouvert'}</span>
                      </span>
                    </div>
                  </div>

                  {/* Specialties chips */}
                  <div className="space-y-1.5">
                    <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                      {language === 'ar' ? 'التخصصات المعتمدة' : 'Spécialités :'}
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {mechanic.specialties.map((spec) => (
                        <span
                          key={spec}
                          className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-slate-800 text-slate-300 border border-slate-700"
                        >
                          {getSpecialtyLabel(spec)}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Supported car brands */}
                  {mechanic.supportedBrands && mechanic.supportedBrands.length > 0 && (
                    <div className="space-y-1">
                      <div className="text-[11px] font-bold text-slate-400 flex items-center gap-1">
                        <Car className="w-3 h-3 text-blue-400" />
                        <span>{language === 'ar' ? 'السيارات المتوافقة' : 'Marques :'}</span>
                      </div>
                      <p className="text-[11px] text-slate-300 line-clamp-1">
                        {mechanic.supportedBrands.join(' • ')}
                      </p>
                    </div>
                  )}
                </div>

                {/* Card Action Buttons */}
                <div className="grid grid-cols-2 gap-2 mt-4 pt-4 border-t border-slate-800">
                  <a
                    href={`tel:${mechanic.phone}`}
                    className="py-2 px-3 bg-slate-800 hover:bg-slate-700 text-slate-100 font-bold rounded-xl text-xs flex items-center justify-center gap-1.5 transition-colors"
                  >
                    <Phone className="w-3.5 h-3.5 text-blue-400" />
                    <span dir="ltr">{formatPhoneNumber(mechanic.phone)}</span>
                  </a>

                  <a
                    href={`https://wa.me/${mechanic.whatsapp || mechanic.phone?.replace(/[^0-9]/g, '')}`}
                    target="_blank"
                    rel="noreferrer"
                    className="py-2 px-3 bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/30 text-emerald-300 font-bold rounded-xl text-xs flex items-center justify-center gap-1.5 transition-colors"
                  >
                    <MessageSquare className="w-3.5 h-3.5 text-emerald-400" />
                    <span>WhatsApp</span>
                  </a>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Mechanic Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-xl p-6 shadow-2xl space-y-4 my-8">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-xl bg-blue-600/20 border border-blue-500/30 flex items-center justify-center text-blue-400 font-bold">
                  <Plus className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-bold text-white text-base">
                    {language === 'ar' ? 'إضافة ورشة صيانة أو ميكانيكي جديد' : 'Enregistrer un Nouvel Atelier / Mécanicien'}
                  </h3>
                  <p className="text-xs text-slate-400">
                    {language === 'ar' ? 'إدراج بيانات الحرفي في الدليل الوطني لقطع الغيار' : 'Ajouter au réseau national des garages partenaires'}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setShowAddModal(false)}
                className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateMechanic} className="space-y-4 text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'اسم الورشة / المحل *' : 'Nom de l\'Atelier / Garage *'}
                  </label>
                  <input
                    type="text"
                    required
                    value={formData.workshopName}
                    onChange={(e) => setFormData({ ...formData, workshopName: e.target.value })}
                    placeholder="ex: Garage Auto Expert Alger"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'اسم الحرفي / المسؤول' : 'Nom du Gérant / Mécanicien'}
                  </label>
                  <input
                    type="text"
                    value={formData.ownerName}
                    onChange={(e) => setFormData({ ...formData, ownerName: e.target.value })}
                    placeholder="ex: M. Karim"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'رقم الهاتف *' : 'Numéro de Téléphone *'}
                  </label>
                  <input
                    type="text"
                    required
                    value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                    placeholder="0550 12 34 56"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'رقم واتساب' : 'WhatsApp'}
                  </label>
                  <input
                    type="text"
                    value={formData.whatsapp}
                    onChange={(e) => setFormData({ ...formData, whatsapp: e.target.value })}
                    placeholder="213550123456"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'الولاية (58 ولاية) *' : 'Wilaya (58 Wilayas) *'}
                  </label>
                  <select
                    value={formData.wilayaCode}
                    onChange={(e) => setFormData({ ...formData, wilayaCode: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-blue-500 cursor-pointer"
                  >
                    {ALGERIAN_WILAYAS.map((w) => (
                      <option key={w.code} value={w.code}>
                        {formatWilayaLabel(w, language)}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-slate-300 font-bold mb-1">
                    {language === 'ar' ? 'البلدية' : 'Commune'}
                  </label>
                  <input
                    type="text"
                    value={formData.commune}
                    onChange={(e) => setFormData({ ...formData, commune: e.target.value })}
                    placeholder="ex: Oued Smar, Es-Senia..."
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-bold mb-1">
                  {language === 'ar' ? 'العنوان بالتفصيل' : 'Adresse Complète'}
                </label>
                <input
                  type="text"
                  value={formData.address}
                  onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                  placeholder="ex: Zone Industrielle, Route Principale"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-slate-100 focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>

              {/* Specialties checklist */}
              <div>
                <label className="block text-slate-300 font-bold mb-1.5">
                  {language === 'ar' ? 'التخصصات والخدمات المقدمة' : 'Spécialités de l\'atelier :'}
                </label>
                <div className="grid grid-cols-2 gap-2 max-h-36 overflow-y-auto p-2 bg-slate-950 rounded-xl border border-slate-800">
                  {SPECIALTY_OPTIONS.map((spec) => {
                    const isChecked = formData.specialties?.includes(spec.id);
                    return (
                      <label
                        key={spec.id}
                        className="flex items-center gap-2 text-slate-300 hover:text-white cursor-pointer select-none"
                      >
                        <input
                          type="checkbox"
                          checked={isChecked}
                          onChange={(e) => {
                            const current = formData.specialties || [];
                            if (e.target.checked) {
                              setFormData({ ...formData, specialties: [...current, spec.id] });
                            } else {
                              setFormData({ ...formData, specialties: current.filter((s) => s !== spec.id) });
                            }
                          }}
                          className="rounded text-blue-600 focus:ring-0"
                        />
                        <span className="text-[11px]">
                          {language === 'ar' ? spec.labelAr : language === 'en' ? spec.labelEn : spec.labelFr}
                        </span>
                      </label>
                    );
                  })}
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-bold mb-1">
                  {language === 'ar' ? 'ملاحظات وتفاصيل إضافية' : 'Description / Équipements'}
                </label>
                <textarea
                  rows={2}
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  placeholder="ex: Scanner toutes marques, banc de freinage, recharge clim..."
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl p-2.5 text-slate-100 focus:outline-none focus:ring-1 focus:ring-blue-500 text-xs"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold rounded-xl"
                >
                  {language === 'ar' ? 'إلغاء' : 'Annuler'}
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-xl shadow-lg shadow-blue-500/25 cursor-pointer"
                >
                  {language === 'ar' ? 'حفظ وتثبيت الورشة' : 'Enregistrer l\'Atelier'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
