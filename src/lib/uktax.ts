// UK income tax, NI and company car tax (BIK) calculations.
//
// Figures are for the 2026/27 tax year, England/Wales/Northern Ireland
// (Scotland sets its own income tax bands and isn't covered here).
// Sources (checked July 2026):
//  - Personal allowance / rate bands: House of Commons Library, "Direct
//    taxes: rates and allowances for 2026/27"; gov.uk/income-tax-rates
//  - National Insurance thresholds: gov.uk "Rates and thresholds for
//    employers 2026 to 2027"
//  - Company car BIK percentages: gov.uk "Work out the appropriate
//    percentage for company car benefits (480: Appendix 2)", 2026/27 table
//
// Simplifications (noted to the user in each calculator): no student loan
// repayments, marriage allowance, salary sacrifice, or pension
// contributions; annual NI thresholds used rather than period-by-period.

export const TAX_YEAR = '2026/27';

const PERSONAL_ALLOWANCE = 12570;
const ALLOWANCE_TAPER_START = 100000;
const BASIC_RATE_BAND = 37700; // width of the 20% band, in taxable income
const HIGHER_RATE_CEILING_TAXABLE = 112570; // taxable-income point where 45% starts (125,140 - 12,570)

const NI_PRIMARY_THRESHOLD = 12570;
const NI_UPPER_EARNINGS_LIMIT = 50270;
const NI_MAIN_RATE = 0.08;
const NI_UPPER_RATE = 0.02;

export interface TaxResult {
  grossAnnual: number;
  personalAllowance: number;
  allowanceReduction: number;
  taxableIncome: number;
  incomeTax: number;
  nationalInsurance: number;
  netAnnual: number;
}

export function calculateTax(grossAnnual: number): TaxResult {
  const gross = Math.max(0, grossAnnual);

  let allowanceReduction = 0;
  if (gross > ALLOWANCE_TAPER_START) {
    allowanceReduction = Math.min(PERSONAL_ALLOWANCE, (gross - ALLOWANCE_TAPER_START) / 2);
  }
  const personalAllowance = PERSONAL_ALLOWANCE - allowanceReduction;
  const taxableIncome = Math.max(0, gross - personalAllowance);

  let incomeTax = 0;
  const basicPortion = Math.min(taxableIncome, BASIC_RATE_BAND);
  incomeTax += basicPortion * 0.2;

  const higherPortion = Math.max(0, Math.min(taxableIncome, HIGHER_RATE_CEILING_TAXABLE) - BASIC_RATE_BAND);
  incomeTax += higherPortion * 0.4;

  const additionalPortion = Math.max(0, taxableIncome - HIGHER_RATE_CEILING_TAXABLE);
  incomeTax += additionalPortion * 0.45;

  let ni = 0;
  if (gross > NI_UPPER_EARNINGS_LIMIT) {
    ni = (NI_UPPER_EARNINGS_LIMIT - NI_PRIMARY_THRESHOLD) * NI_MAIN_RATE + (gross - NI_UPPER_EARNINGS_LIMIT) * NI_UPPER_RATE;
  } else if (gross > NI_PRIMARY_THRESHOLD) {
    ni = (gross - NI_PRIMARY_THRESHOLD) * NI_MAIN_RATE;
  }

  return {
    grossAnnual: gross,
    personalAllowance,
    allowanceReduction,
    taxableIncome,
    incomeTax: round2(incomeTax),
    nationalInsurance: round2(ni),
    netAnnual: round2(gross - incomeTax - ni),
  };
}

// Estimate the gross salary needed to produce a target net (take-home)
// income, via binary search over calculateTax (monotonic in gross).
export function grossForTargetNet(targetNet: number): number {
  let lo = 0;
  let hi = Math.max(targetNet * 2, 200000);
  for (let i = 0; i < 60; i++) {
    const mid = (lo + hi) / 2;
    const net = calculateTax(mid).netAnnual;
    if (net < targetNet) {
      lo = mid;
    } else {
      hi = mid;
    }
  }
  return round2((lo + hi) / 2);
}

function round2(n: number): number {
  return Math.round(n * 100) / 100;
}

// --- Company car (Benefit in Kind) ---

// 2026/27 CO2 bands for petrol/conventional-hybrid cars (WLTP), 51g/km and
// above. 1-50g/km bands are keyed by electric-only range instead (handled
// separately for PHEVs). CO2 is rounded down to the nearest 5g/km by HMRC
// convention before lookup, except the lowest thresholds below.
const PETROL_CO2_BANDS: Array<[number, number]> = [
  [54, 17], [59, 18], [64, 19], [69, 20], [74, 21], [79, 21], [84, 22], [89, 23],
  [94, 24], [99, 25], [104, 26], [109, 27], [114, 28], [119, 29], [124, 30],
  [129, 31], [134, 32], [139, 33], [144, 34], [149, 35], [154, 36], [159, 37],
];

export type FuelType = 'electric' | 'petrol' | 'diesel' | 'phev';

export interface CarTaxInput {
  p11d: number;
  co2: number;
  fuelType: FuelType;
  electricRangeMiles?: number;
  dieselNonRde2?: boolean;
  marginalTaxRate: 0.2 | 0.4 | 0.45;
}

export function bikPercentage(input: CarTaxInput): number {
  let pct: number;
  if (input.fuelType === 'electric' || input.co2 === 0) {
    pct = 4;
  } else if (input.co2 <= 50) {
    // 1-50g/km CO2 is banded by electric-only range for ALL cars in this
    // bracket, not just plug-in hybrids — a non-plug-in car here has
    // ~0 electric range and lands in the bottom (16%) bucket.
    const range = input.fuelType === 'phev' ? input.electricRangeMiles ?? 0 : 0;
    if (range >= 130) pct = 4;
    else if (range >= 70) pct = 7;
    else if (range >= 40) pct = 10;
    else if (range >= 30) pct = 14;
    else pct = 16;
  } else {
    // HMRC rounds the CO2 figure DOWN to the nearest 5 g/km before lookup.
    const co2Rounded = Math.floor(input.co2 / 5) * 5;
    const band = PETROL_CO2_BANDS.find(([ceiling]) => co2Rounded <= ceiling);
    pct = band ? band[1] : 37;
    if (input.fuelType === 'diesel' && input.dieselNonRde2) {
      pct = Math.min(37, pct + 4);
    }
  }
  return Math.min(37, pct);
}

export function carBenefitTax(input: CarTaxInput): { bikPercent: number; annualBenefit: number; annualTax: number } {
  const bikPercent = bikPercentage(input);
  const annualBenefit = round2(input.p11d * (bikPercent / 100));
  const annualTax = round2(annualBenefit * input.marginalTaxRate);
  return { bikPercent, annualBenefit, annualTax };
}
