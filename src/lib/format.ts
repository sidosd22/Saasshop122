/**
 * Utility functions for standard Algerian and North African number and currency formatting.
 * Uses Unicode Bidirectional Isolation (\u2067 First-Strong Isolate & \u2069 Pop Directional Isolate)
 * and Left-to-Right Marks (\u200E) to guarantee numbers, prices, and currencies remain 100% stable
 * in RTL (Arabic) and LTR (French, English) modes without digit flipping or reversing.
 */

export function formatRawNumber(
  amount: number | string | undefined | null,
  minDecimals: number = 0,
  maxDecimals: number = 2
): string {
  if (amount === undefined || amount === null || amount === '') return '0';
  const num = Number(amount);
  if (isNaN(num)) return '0';

  // Format with en-US grouping
  const formatted = num.toLocaleString('en-US', {
    minimumFractionDigits: minDecimals,
    maximumFractionDigits: maxDecimals,
    useGrouping: true,
  });

  // Convert comma to space for standard Algerian/French accounting format: 15,000.50 -> 15 000.50
  return formatted.replace(/,/g, ' ').replace(/[\u202f\u00a0/]/g, ' ').trim();
}

/**
 * Encapsulates a formatted number within Unicode First-Strong Isolate (\u2067)
 * to prevent number flipping when embedded inside right-to-left sentences.
 */
export function formatNumber(
  amount: number | string | undefined | null,
  minDecimals: number = 0,
  maxDecimals: number = 2
): string {
  const num = formatRawNumber(amount, minDecimals, maxDecimals);
  return `\u2067${num}\u2069`;
}

/**
 * Formats a currency amount with Unicode Directional Isolation.
 */
export function formatCurrency(
  amount: number | string | undefined | null,
  symbol: string = 'DA',
  minDecimals: number = 0,
  maxDecimals: number = 2
): string {
  const num = formatRawNumber(amount, minDecimals, maxDecimals);
  // Strictly isolate number and symbol with First-Strong Isolate (\u2067) and Pop Directional Isolate (\u2069)
  return `\u2067${num} ${symbol}\u2069`;
}

/**
 * Standard Algerian Dinar (DA / DZD) Currency Formatter.
 */
export function formatDA(
  amount: number | string | undefined | null,
  currencySymbol: string = 'DA',
  minDecimals: number = 0,
  maxDecimals: number = 2
): string {
  return formatCurrency(amount, currencySymbol, minDecimals, maxDecimals);
}

export function formatDZD(amount: number | string | undefined | null): string {
  return formatDA(amount, 'DA', 0, 2);
}

export function formatUSDT(
  amount: number | string | undefined | null,
  minDecimals: number = 0,
  maxDecimals: number = 2
): string {
  return formatCurrency(amount, 'USDT', minDecimals, maxDecimals);
}

export function formatEUR(
  amount: number | string | undefined | null,
  minDecimals: number = 0,
  maxDecimals: number = 2
): string {
  return formatCurrency(amount, '€', minDecimals, maxDecimals);
}

export function formatUSD(
  amount: number | string | undefined | null,
  minDecimals: number = 0,
  maxDecimals: number = 2
): string {
  return formatCurrency(amount, '$', minDecimals, maxDecimals);
}

/**
 * Isolate any numeric or code string from RTL bleed
 */
export function isolateText(text: string | number | undefined | null): string {
  if (text === undefined || text === null) return '';
  return `\u2067${String(text)}\u2069`;
}

/**
 * Formats phone numbers safely without flipping in RTL contexts.
 */
export function formatPhoneNumber(phone: string | undefined | null): string {
  if (!phone) return '';
  return `\u2067${phone}\u2069`;
}

/**
 * Formats percentage with isolation
 */
export function formatPercent(value: number | string | undefined | null): string {
  if (value === undefined || value === null) return '0%';
  const num = Number(value);
  if (isNaN(num)) return '0%';
  return `\u2067${num}%\u2069`;
}
