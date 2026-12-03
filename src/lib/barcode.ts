/**
 * Lightweight Code128 SVG Barcode Renderer
 */

// Simple Code128 Code B pattern table for alphanumeric barcodes
const CODE128B_PATTERNS: { [key: string]: string } = {
  ' ': '2118', '!': '2181', '"': '2811', '#': '1112', '$': '1211', '%': '2111',
  '&': '1121', "'": '1221', '(': '2121', ')': '2211', '*': '1113', '+': '1311',
  ',': '2113', '-': '2311', '.': '1123', '/': '1321', '0': '2131', '1': '2331',
  '2': '1133', '3': '1333', '4': '1122', '5': '1222', '6': '2122', '7': '2212',
  '8': '2221', '9': '1231', ':': '1322', ';': '2132', '<': '2231', '=': '3121',
  '>': '3112', '?': '3211', '@': '3311', 'A': '1114', 'B': '1314', 'C': '1413',
  'D': '1143', 'E': '1242', 'F': '1422', 'G': '1124', 'H': '1224', 'I': '1421',
  'J': '1412', 'K': '1132', 'L': '1232', 'M': '1431', 'N': '1511', 'O': '1151',
  'P': '1511', 'Q': '2114', 'R': '2141', 'S': '4111', 'T': '1114', 'U': '2114',
  'V': '1411', 'W': '4111', 'X': '1114', 'Y': '1141', 'Z': '4111'
};

export function generateBarcodeSVG(code: string, width = 200, height = 60): string {
  const cleanCode = (code || '1234567890123').toUpperCase().replace(/[^A-Z0-9-.]/g, '');
  const barWidth = 2;
  const padding = 10;
  
  let currentX = padding;
  let barsHTML = '';

  // Start pattern Code 128B
  const startPattern = '211214'; // Start B
  for (let i = 0; i < startPattern.length; i++) {
    const w = parseInt(startPattern[i], 10) * barWidth;
    if (i % 2 === 0) {
      barsHTML += `<rect x="${currentX}" y="5" width="${w}" height="${height - 22}" fill="currentColor" />`;
    }
    currentX += w;
  }

  // Character patterns
  for (let c = 0; c < cleanCode.length; c++) {
    const char = cleanCode[c];
    const pat = CODE128B_PATTERNS[char] || '1111';
    for (let i = 0; i < pat.length; i++) {
      const w = parseInt(pat[i], 10) * barWidth;
      if (i % 2 === 0) {
        barsHTML += `<rect x="${currentX}" y="5" width="${w}" height="${height - 22}" fill="currentColor" />`;
      }
      currentX += w;
    }
  }

  // Stop pattern
  const stopPattern = '2331112';
  for (let i = 0; i < stopPattern.length; i++) {
    const w = parseInt(stopPattern[i], 10) * barWidth;
    if (i % 2 === 0) {
      barsHTML += `<rect x="${currentX}" y="5" width="${w}" height="${height - 22}" fill="currentColor" />`;
    }
    currentX += w;
  }

  const totalWidth = currentX + padding;

  return `<svg viewBox="0 0 ${totalWidth} ${height}" xmlns="http://www.w3.org/2000/svg" class="w-full h-auto">
    <rect width="${totalWidth}" height="${height}" fill="transparent"/>
    <g class="text-gray-900 dark:text-gray-100">${barsHTML}</g>
    <text x="${totalWidth / 2}" y="${height - 4}" font-family="monospace" font-size="11" font-weight="bold" text-anchor="middle" fill="currentColor">${cleanCode}</text>
  </svg>`;
}

export function generateRandomBarcode(): string {
  const prefix = '613'; // Algeria barcode prefix EAN-13 style
  const random8 = Math.floor(10000000 + Math.random() * 90000000).toString();
  const raw = prefix + random8;
  
  // Simple checksum calculation for EAN-13
  let sum = 0;
  for (let i = 0; i < 11; i++) {
    const digit = parseInt(raw[i], 10);
    sum += i % 2 === 0 ? digit : digit * 3;
  }
  const check = (10 - (sum % 10)) % 10;
  return raw + check;
}
