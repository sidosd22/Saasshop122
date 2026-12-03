export interface AlgerianWilaya {
  code: string;
  codeNumber: number;
  nameAr: string;
  nameFr: string;
  nameEn: string;
  dairasCount?: number;
  region: 'Centre' | 'Est' | 'Ouest' | 'Sud' | 'Grand Sud';
  postalCodePrefix: string;
}

export const ALGERIAN_WILAYAS: AlgerianWilaya[] = [
  { code: '01', codeNumber: 1, nameAr: 'أدرار', nameFr: 'Adrar', nameEn: 'Adrar', region: 'Sud', postalCodePrefix: '01' },
  { code: '02', codeNumber: 2, nameAr: 'الشلف', nameFr: 'Chlef', nameEn: 'Chlef', region: 'Centre', postalCodePrefix: '02' },
  { code: '03', codeNumber: 3, nameAr: 'الأغواط', nameFr: 'Laghouat', nameEn: 'Laghouat', region: 'Sud', postalCodePrefix: '03' },
  { code: '04', codeNumber: 4, nameAr: 'أم البواقي', nameFr: 'Oum El Bouaghi', nameEn: 'Oum El Bouaghi', region: 'Est', postalCodePrefix: '04' },
  { code: '05', codeNumber: 5, nameAr: 'باتنة', nameFr: 'Batna', nameEn: 'Batna', region: 'Est', postalCodePrefix: '05' },
  { code: '06', codeNumber: 6, nameAr: 'بجاية', nameFr: 'Béjaïa', nameEn: 'Bejaia', region: 'Centre', postalCodePrefix: '06' },
  { code: '07', codeNumber: 7, nameAr: 'بسكرة', nameFr: 'Biskra', nameEn: 'Biskra', region: 'Est', postalCodePrefix: '07' },
  { code: '08', codeNumber: 8, nameAr: 'بشار', nameFr: 'Béchar', nameEn: 'Bechar', region: 'Sud', postalCodePrefix: '08' },
  { code: '09', codeNumber: 9, nameAr: 'البليدة', nameFr: 'Blida', nameEn: 'Blida', region: 'Centre', postalCodePrefix: '09' },
  { code: '10', codeNumber: 10, nameAr: 'البويرة', nameFr: 'Bouira', nameEn: 'Bouira', region: 'Centre', postalCodePrefix: '10' },
  { code: '11', codeNumber: 11, nameAr: 'تمنراست', nameFr: 'Tamanrasset', nameEn: 'Tamanrasset', region: 'Grand Sud', postalCodePrefix: '11' },
  { code: '12', codeNumber: 12, nameAr: 'تبسة', nameFr: 'Tébessa', nameEn: 'Tebessa', region: 'Est', postalCodePrefix: '12' },
  { code: '13', codeNumber: 13, nameAr: 'تلمسان', nameFr: 'Tlemcen', nameEn: 'Tlemcen', region: 'Ouest', postalCodePrefix: '13' },
  { code: '14', codeNumber: 14, nameAr: 'تيارت', nameFr: 'Tiaret', nameEn: 'Tiaret', region: 'Ouest', postalCodePrefix: '14' },
  { code: '15', codeNumber: 15, nameAr: 'تيزي وزو', nameFr: 'Tizi Ouzou', nameEn: 'Tizi Ouzou', region: 'Centre', postalCodePrefix: '15' },
  { code: '16', codeNumber: 16, nameAr: 'الجزائر العاصمة', nameFr: 'Alger', nameEn: 'Algiers', region: 'Centre', postalCodePrefix: '16' },
  { code: '17', codeNumber: 17, nameAr: 'الجلفة', nameFr: 'Djelfa', nameEn: 'Djelfa', region: 'Centre', postalCodePrefix: '17' },
  { code: '18', codeNumber: 18, nameAr: 'جيجل', nameFr: 'Jijel', nameEn: 'Jijel', region: 'Est', postalCodePrefix: '18' },
  { code: '19', codeNumber: 19, nameAr: 'سطيف', nameFr: 'Sétif', nameEn: 'Setif', region: 'Est', postalCodePrefix: '19' },
  { code: '20', codeNumber: 20, nameAr: 'سعيدة', nameFr: 'Saïda', nameEn: 'Saida', region: 'Ouest', postalCodePrefix: '20' },
  { code: '21', codeNumber: 21, nameAr: 'سكيكدة', nameFr: 'Skikda', nameEn: 'Skikda', region: 'Est', postalCodePrefix: '21' },
  { code: '22', codeNumber: 22, nameAr: 'سيدي بلعباس', nameFr: 'Sidi Bel Abbès', nameEn: 'Sidi Bel Abbes', region: 'Ouest', postalCodePrefix: '22' },
  { code: '23', codeNumber: 23, nameAr: 'عنابة', nameFr: 'Annaba', nameEn: 'Annaba', region: 'Est', postalCodePrefix: '23' },
  { code: '24', codeNumber: 24, nameAr: 'قالمة', nameFr: 'Guelma', nameEn: 'Guelma', region: 'Est', postalCodePrefix: '24' },
  { code: '25', codeNumber: 25, nameAr: 'قسنطينة', nameFr: 'Constantine', nameEn: 'Constantine', region: 'Est', postalCodePrefix: '25' },
  { code: '26', codeNumber: 26, nameAr: 'المدية', nameFr: 'Médéa', nameEn: 'Medea', region: 'Centre', postalCodePrefix: '26' },
  { code: '27', codeNumber: 27, nameAr: 'مستغانم', nameFr: 'Mostaganem', nameEn: 'Mostaganem', region: 'Ouest', postalCodePrefix: '27' },
  { code: '28', codeNumber: 28, nameAr: 'المسيلة', nameFr: "M'Sila", nameEn: "M'Sila", region: 'Centre', postalCodePrefix: '28' },
  { code: '29', codeNumber: 29, nameAr: 'معسكر', nameFr: 'Mascara', nameEn: 'Mascara', region: 'Ouest', postalCodePrefix: '29' },
  { code: '30', codeNumber: 30, nameAr: 'ورقلة', nameFr: 'Ouargla', nameEn: 'Ouargla', region: 'Sud', postalCodePrefix: '30' },
  { code: '31', codeNumber: 31, nameAr: 'وهران', nameFr: 'Oran', nameEn: 'Oran', region: 'Ouest', postalCodePrefix: '31' },
  { code: '32', codeNumber: 32, nameAr: 'البيض', nameFr: 'El Bayadh', nameEn: 'El Bayadh', region: 'Ouest', postalCodePrefix: '32' },
  { code: '33', codeNumber: 33, nameAr: 'إليزي', nameFr: 'Illizi', nameEn: 'Illizi', region: 'Grand Sud', postalCodePrefix: '33' },
  { code: '34', codeNumber: 34, nameAr: 'برج بوعريريج', nameFr: 'Bordj Bou Arréridj', nameEn: 'Bordj Bou Arreridj', region: 'Est', postalCodePrefix: '34' },
  { code: '35', codeNumber: 35, nameAr: 'بومرداس', nameFr: 'Boumerdès', nameEn: 'Boumerdes', region: 'Centre', postalCodePrefix: '35' },
  { code: '36', codeNumber: 36, nameAr: 'الطارف', nameFr: 'El Tarf', nameEn: 'El Tarf', region: 'Est', postalCodePrefix: '36' },
  { code: '37', codeNumber: 37, nameAr: 'تندوف', nameFr: 'Tindouf', nameEn: 'Tindouf', region: 'Grand Sud', postalCodePrefix: '37' },
  { code: '38', codeNumber: 38, nameAr: 'تسمسيلت', nameFr: 'Tissemsilt', nameEn: 'Tissemsilt', region: 'Ouest', postalCodePrefix: '38' },
  { code: '39', codeNumber: 39, nameAr: 'الوادي', nameFr: 'El Oued', nameEn: 'El Oued', region: 'Sud', postalCodePrefix: '39' },
  { code: '40', codeNumber: 40, nameAr: 'خنشلة', nameFr: 'Khenchela', nameEn: 'Khenchela', region: 'Est', postalCodePrefix: '40' },
  { code: '41', codeNumber: 41, nameAr: 'سوق أهراس', nameFr: 'Souk Ahras', nameEn: 'Souk Ahras', region: 'Est', postalCodePrefix: '41' },
  { code: '42', codeNumber: 42, nameAr: 'تيبازة', nameFr: 'Tipaza', nameEn: 'Tipaza', region: 'Centre', postalCodePrefix: '42' },
  { code: '43', codeNumber: 43, nameAr: 'ميلة', nameFr: 'Mila', nameEn: 'Mila', region: 'Est', postalCodePrefix: '43' },
  { code: '44', codeNumber: 44, nameAr: 'عين الدفلى', nameFr: 'Aïn Defla', nameEn: 'Ain Defla', region: 'Centre', postalCodePrefix: '44' },
  { code: '45', codeNumber: 45, nameAr: 'النعامة', nameFr: 'Naâma', nameEn: 'Naama', region: 'Ouest', postalCodePrefix: '45' },
  { code: '46', codeNumber: 46, nameAr: 'عين تموشنت', nameFr: 'Aïn Témouchent', nameEn: 'Ain Temouchent', region: 'Ouest', postalCodePrefix: '46' },
  { code: '47', codeNumber: 47, nameAr: 'غرداية', nameFr: 'Ghardaïa', nameEn: 'Ghardaia', region: 'Sud', postalCodePrefix: '47' },
  { code: '48', codeNumber: 48, nameAr: 'غليزان', nameFr: 'Relizane', nameEn: 'Relizane', region: 'Ouest', postalCodePrefix: '48' },
  { code: '49', codeNumber: 49, nameAr: 'تيميمون', nameFr: 'Timimoun', nameEn: 'Timimoun', region: 'Grand Sud', postalCodePrefix: '49' },
  { code: '50', codeNumber: 50, nameAr: 'برج باجي مختار', nameFr: 'Bordj Badji Mokhtar', nameEn: 'Bordj Badji Mokhtar', region: 'Grand Sud', postalCodePrefix: '50' },
  { code: '51', codeNumber: 51, nameAr: 'أولاد جلال', nameFr: 'Ouled Djellal', nameEn: 'Ouled Djellal', region: 'Sud', postalCodePrefix: '51' },
  { code: '52', codeNumber: 52, nameAr: 'بني عباس', nameFr: 'Béni Abbès', nameEn: 'Beni Abbes', region: 'Sud', postalCodePrefix: '52' },
  { code: '53', codeNumber: 53, nameAr: 'عين صالح', nameFr: 'In Salah', nameEn: 'In Salah', region: 'Grand Sud', postalCodePrefix: '53' },
  { code: '54', codeNumber: 54, nameAr: 'عين قزام', nameFr: 'In Guezzam', nameEn: 'In Guezzam', region: 'Grand Sud', postalCodePrefix: '54' },
  { code: '55', codeNumber: 55, nameAr: 'تقرت', nameFr: 'Touggourt', nameEn: 'Touggourt', region: 'Sud', postalCodePrefix: '55' },
  { code: '56', codeNumber: 56, nameAr: 'جانت', nameFr: 'Djanet', nameEn: 'Djanet', region: 'Grand Sud', postalCodePrefix: '56' },
  { code: '57', codeNumber: 57, nameAr: 'المغير', nameFr: "El M'Ghair", nameEn: "El M'Ghair", region: 'Sud', postalCodePrefix: '57' },
  { code: '58', codeNumber: 58, nameAr: 'المنيعة', nameFr: 'El Meniaa', nameEn: 'El Meniaa', region: 'Sud', postalCodePrefix: '58' },
];

export function getWilayaByCode(code: string | number): AlgerianWilaya | undefined {
  const normalized = typeof code === 'number' ? code.toString().padStart(2, '0') : code.padStart(2, '0');
  return ALGERIAN_WILAYAS.find((w) => w.code === normalized);
}

export function formatWilayaLabel(wilaya: AlgerianWilaya, lang: 'ar' | 'fr' | 'en' = 'fr'): string {
  if (lang === 'ar') {
    return `${wilaya.code} - ${wilaya.nameAr}`;
  }
  if (lang === 'en') {
    return `${wilaya.code} - ${wilaya.nameEn}`;
  }
  return `${wilaya.code} - ${wilaya.nameFr}`;
}
