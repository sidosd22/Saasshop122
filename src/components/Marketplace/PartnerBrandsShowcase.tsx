import React, { useState } from 'react';
import {
  Award,
  ExternalLink,
  MessageCircle,
  Phone,
  Sparkles,
  ShieldCheck,
  Building2,
  ChevronRight,
  Search,
  Star,
  CheckCircle2,
} from 'lucide-react';
import { PartnerBrand } from '../../types';
import { useLanguage } from '../../context/LanguageContext';

export const DEFAULT_PARTNER_BRANDS: PartnerBrand[] = [
  {
    id: 'bosch_algerie',
    name: 'Bosch Automotive DZ',
    logoUrl: 'https://images.unsplash.com/photo-1558981403-c5f9899a28bc?w=150',
    taglineFr: 'Leader Mondial des Technologies & Pièces Automobiles',
    taglineAr: 'الرائد العالمي في تكنولوجيا وقطع غيار السيارات',
    taglineEn: 'Global Leader in Automotive Technology & Parts',
    descriptionFr: 'Distributeur officiel certifié pour l\'Algérie et le Maghreb. Systèmes de freinage, filtration, bougies, injecteurs et électronique.',
    descriptionAr: 'الموزع الرسمي المعتمد في الجزائر والمغرب العربي. أنظمة الفرامل، الفلاتر، شمعات الاحتراق، والحقن الإلكتروني.',
    descriptionEn: 'Certified official distributor in Algeria & North Africa. Braking systems, filtration, spark plugs, injection and electronics.',
    originCountry: 'Allemagne 🇩🇪',
    specialtyFr: 'Freinage, Électronique & Filtration',
    specialtyAr: 'الفرامل، الإلكترونيات والفلاتر',
    specialtyEn: 'Braking, Electronics & Filtration',
    phone: '+213 550 12 34 56',
    whatsapp: '213550123456',
    website: 'https://www.bosch-automotive.com',
    isOfficialPartner: true,
    partnerTier: 'platinum',
    featuredProductsCount: 145,
    rating: 4.9,
  },
  {
    id: 'valeo_north_africa',
    name: 'Valeo Service North Africa',
    logoUrl: 'https://images.unsplash.com/photo-1580273916550-e323be2ae537?w=150',
    taglineFr: 'Équipementier Automobile d\'Origine & Première Monte',
    taglineAr: 'المعدات الأصلية وقطع غيار التركيب الأول للمصانع',
    taglineEn: 'Original Equipment Manufacturer & First Fit Auto Parts',
    descriptionFr: 'Kits d\'embrayage, systèmes d\'éclairage, thermique moteur, essuie-glaces Silencio et alternateurs d\'origine.',
    descriptionAr: 'أطقم الدبرياج (Embrayage)، الإضاءة والمصابيح، تبريد المحرك، مساحات الزجاج ومولدات الكهرباء الأصلية.',
    descriptionEn: 'Clutch kits, lighting systems, engine cooling, Silencio wiper blades and OEM alternators.',
    originCountry: 'France 🇫🇷',
    specialtyFr: 'Embrayage, Éclairage & Refroidissement',
    specialtyAr: 'الدبرياج، الإنارة والتبريد',
    specialtyEn: 'Clutch, Lighting & Cooling',
    phone: '+213 554 98 76 54',
    whatsapp: '213554987654',
    website: 'https://www.valeo.com',
    isOfficialPartner: true,
    partnerTier: 'platinum',
    featuredProductsCount: 98,
    rating: 4.8,
  },
  {
    id: 'febi_bilstein_dz',
    name: 'febi bilstein / bilstein group',
    logoUrl: 'https://images.unsplash.com/photo-1617814076367-b759c7d7e738?w=150',
    taglineFr: 'Solutions de Qualité Allemande pour Véhicules Légers & Utilitaires',
    taglineAr: 'حلول الجودة الألمانية للمركبات الخفيفة والنفعية',
    taglineEn: 'German Quality Solutions for Passenger & Commercial Vehicles',
    descriptionFr: 'Suspension, direction, distribution par chaîne et pièces moteur haute durabilité pour le marché nord-africain.',
    descriptionAr: 'نظام التعليق والتوجيه (Suspension)، سلاسل التوزيع وقطع المحرك عالية التحمل للسوق المغاربي.',
    descriptionEn: 'Steering & suspension, chain drive components and high-durability engine parts.',
    originCountry: 'Allemagne 🇩🇪',
    specialtyFr: 'Suspension, Direction & Distribution',
    specialtyAr: 'التعليق، التوجيه وسلاسل المحرك',
    specialtyEn: 'Suspension, Steering & Timing',
    phone: '+213 560 44 33 22',
    whatsapp: '213560443322',
    isOfficialPartner: true,
    partnerTier: 'gold',
    featuredProductsCount: 84,
    rating: 4.9,
  },
  {
    id: 'brembo_dz',
    name: 'Brembo Brake Systems',
    logoUrl: 'https://images.unsplash.com/photo-1600705722908-bab1e61c0b4d?w=150',
    taglineFr: 'Excellence Italienne du Freinage Haute Performance',
    taglineAr: 'التميز الإيطالي في أنظمة الفرامل عالية الأداء',
    taglineEn: 'Italian Excellence in High-Performance Braking Systems',
    descriptionFr: 'Disques de frein ventilés, plaquettes Premium et liquide de frein certifié pour toutes marques européennes et asiatiques.',
    descriptionAr: 'أقراص الفرامل المهواة، صفائح الفرامل الممتازة وزيوت الفرامل المعتمدة لجميع الماركات الأوروبية والآسيوية.',
    descriptionEn: 'Ventilated brake discs, premium brake pads, and certified brake fluid for European & Asian vehicles.',
    originCountry: 'Italie 🇮🇹',
    specialtyFr: 'Disques & Plaquettes de Frein',
    specialtyAr: 'أقراص وصفائح الفرامل',
    specialtyEn: 'Brake Discs & Pads',
    phone: '+213 551 77 88 99',
    whatsapp: '213551778899',
    isOfficialPartner: true,
    partnerTier: 'gold',
    featuredProductsCount: 62,
    rating: 4.95,
  },
  {
    id: 'totalenergies_lub_dz',
    name: 'TotalEnergies Lubrifiants DZ',
    logoUrl: 'https://images.unsplash.com/photo-1542314831-c6a4d27e53f1?w=150',
    taglineFr: 'Huiles Moteur Quartz & Fluides Techniques Homologués',
    taglineAr: 'زيوت المحركات Quartz والسوائل التقنية المعتمدة',
    taglineEn: 'Quartz Engine Oils & Certified Technical Fluids',
    descriptionFr: 'Huiles 5W30, 5W40 Quartz Ineo, liquides de refroidissement et transmissions pour flottes et particuliers.',
    descriptionAr: 'زيوت المحرك 5W30 و 5W40 كوارتز، سوائل التبريد وزيوت علب السرعة المعتمدة للمركبات.',
    descriptionEn: 'Quartz Ineo 5W30, 5W40 motor oils, coolant fluids and transmission lubricants.',
    originCountry: 'France 🇫🇷',
    specialtyFr: 'Huiles & Lubrifiants Moteur',
    specialtyAr: 'الزيوت ومواد التشحيم',
    specialtyEn: 'Engine Oils & Lubricants',
    phone: '+213 559 11 22 33',
    whatsapp: '213559112233',
    isOfficialPartner: true,
    partnerTier: 'platinum',
    featuredProductsCount: 110,
    rating: 4.85,
  },
];

interface PartnerBrandsShowcaseProps {
  onSelectBrand?: (brandName: string) => void;
}

export const PartnerBrandsShowcase: React.FC<PartnerBrandsShowcaseProps> = ({ onSelectBrand }) => {
  const { language, t } = useLanguage();
  const [partners] = useState<PartnerBrand[]>(DEFAULT_PARTNER_BRANDS);
  const [filterQuery, setFilterQuery] = useState('');

  const filteredPartners = partners.filter((p) => {
    const q = filterQuery.toLowerCase().trim();
    if (!q) return true;
    return (
      p.name.toLowerCase().includes(q) ||
      (p.specialtyFr && p.specialtyFr.toLowerCase().includes(q)) ||
      (p.specialtyAr && p.specialtyAr.toLowerCase().includes(q)) ||
      (p.originCountry && p.originCountry.toLowerCase().includes(q))
    );
  });

  return (
    <div className="bg-gradient-to-br from-slate-900 via-[#1e293b] to-slate-900 border border-amber-500/30 rounded-2xl p-5 md:p-6 space-y-5 shadow-xl">
      {/* Header section with Partner Badge */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-700/80 pb-4">
        <div className="space-y-1">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-300 text-xs font-black">
            <Sparkles className="w-3.5 h-3.5 text-amber-400 animate-pulse" />
            <span>{t('marketplace.partnerBrandsTitle')}</span>
          </div>
          <h2 className="text-xl md:text-2xl font-black text-white tracking-tight flex items-center gap-2">
            <span>{t('marketplace.officialPartners')}</span>
            <ShieldCheck className="w-5 h-5 text-cyan-400" />
          </h2>
          <p className="text-xs text-slate-300 max-w-xl">
            {t('marketplace.partnerBrandsSubtitle')}
          </p>
        </div>

        {/* Quick Filter */}
        <div className="relative w-full sm:w-64">
          <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={filterQuery}
            onChange={(e) => setFilterQuery(e.target.value)}
            placeholder={language === 'ar' ? 'بحث في الماركات الشريكة...' : 'Rechercher une marque partenaire...'}
            className="w-full pl-9 pr-3 py-2 text-xs bg-slate-950/80 border border-slate-700 rounded-xl text-slate-200 placeholder-slate-400 focus:outline-none focus:border-amber-400"
          />
        </div>
      </div>

      {/* Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredPartners.map((brand) => {
          const tagline =
            language === 'ar'
              ? brand.taglineAr || brand.taglineFr
              : language === 'en'
              ? brand.taglineEn || brand.taglineFr
              : brand.taglineFr;

          const specialty =
            language === 'ar'
              ? brand.specialtyAr || brand.specialtyFr
              : language === 'en'
              ? brand.specialtyEn || brand.specialtyFr
              : brand.specialtyFr;

          const description =
            language === 'ar'
              ? brand.descriptionAr || brand.descriptionFr
              : language === 'en'
              ? brand.descriptionEn || brand.descriptionFr
              : brand.descriptionFr;

          const cleanPhone = (brand.phone || '+213550000000').replace(/[^0-9]/g, '');
          const waMsg = encodeURIComponent(
            language === 'ar'
              ? `السلام عليكم، أتواصل معكم عبر منصة Garage Manager DZ للاستفسار عن قطع الغيار المعتمدة لعلامة ${brand.name}`
              : `Bonjour, je vous contacte via la marketplace Garage Manager DZ concernant les pièces officielles ${brand.name}`
          );

          return (
            <div
              key={brand.id}
              className="bg-slate-950/90 rounded-2xl border border-slate-800 hover:border-amber-400/60 p-4 flex flex-col justify-between space-y-4 transition-all duration-200 group hover:shadow-xl hover:shadow-amber-500/5 relative overflow-hidden"
            >
              {/* Platinum / Gold Tier Ribbon */}
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-1.5">
                  <span className="text-[10px] uppercase font-black px-2 py-0.5 rounded-full bg-gradient-to-r from-amber-500 to-yellow-400 text-slate-950 shadow-sm flex items-center gap-1">
                    <Award className="w-3 h-3 text-slate-950" />
                    <span>
                      {brand.partnerTier === 'platinum'
                        ? t('marketplace.partnerTierPlatinum')
                        : t('marketplace.partnerTierGold')}
                    </span>
                  </span>
                </div>
                <span className="text-[11px] font-semibold text-slate-400">{brand.originCountry}</span>
              </div>

              {/* Brand Title & Info */}
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-extrabold text-white text-base group-hover:text-amber-300 transition-colors">
                    {brand.name}
                  </h3>
                  {brand.rating && (
                    <div className="flex items-center gap-1 text-xs font-bold text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded-lg border border-amber-500/20">
                      <Star className="w-3 h-3 fill-amber-400 text-amber-400" />
                      <span>{brand.rating}</span>
                    </div>
                  )}
                </div>

                <p className="text-xs font-bold text-cyan-400">{tagline}</p>
                <p className="text-[11px] text-slate-300 leading-relaxed line-clamp-2">{description}</p>
              </div>

              {/* Specialty & Stock stats */}
              <div className="pt-2 border-t border-slate-800 flex items-center justify-between text-[11px] text-slate-400">
                <span className="font-medium text-slate-300 truncate max-w-[180px]">{specialty}</span>
                {brand.featuredProductsCount && (
                  <span className="text-[10px] text-emerald-400 font-bold bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                    +{brand.featuredProductsCount} {language === 'ar' ? 'قطعة معتمدة' : 'Réf certifiées'}
                  </span>
                )}
              </div>

              {/* Actions: WhatsApp / Call / View Catalog */}
              <div className="pt-1 flex items-center gap-2">
                {onSelectBrand && (
                  <button
                    type="button"
                    onClick={() => onSelectBrand(brand.name)}
                    className="flex-1 py-2 px-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold rounded-xl border border-slate-700 transition-all flex items-center justify-center gap-1 cursor-pointer"
                    title={t('marketplace.viewPartnerProducts')}
                  >
                    <span>{t('marketplace.viewPartnerProducts')}</span>
                    <ChevronRight className="w-3.5 h-3.5 text-amber-400" />
                  </button>
                )}

                {brand.whatsapp && (
                  <a
                    href={`https://wa.me/${brand.whatsapp}?text=${waMsg}`}
                    target="_blank"
                    rel="noreferrer"
                    className="p-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl shadow transition-all flex items-center justify-center cursor-pointer"
                    title={t('marketplace.negotiateWhatsApp')}
                  >
                    <MessageCircle className="w-4 h-4" />
                  </a>
                )}

                {brand.phone && (
                  <a
                    href={`tel:${cleanPhone}`}
                    className="p-2 bg-slate-800 hover:bg-slate-700 text-cyan-400 rounded-xl border border-slate-700 transition-all flex items-center justify-center"
                    title={t('marketplace.callDirect')}
                  >
                    <Phone className="w-4 h-4" />
                  </a>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
