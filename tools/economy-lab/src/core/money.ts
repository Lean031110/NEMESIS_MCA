/**
 * Dinero entero en unidades menores.
 *
 * CUP y CUP-R se expresan en centavos (1 CUP = 100). NEM se expresa en unidades
 * enteras de NEM (sin subdivisiones) para impedir fracciones de la moneda premium.
 * Ninguna cantidad monetaria usa float: todas las operaciones son enteras y el
 * redondeo es explícito y determinista (medio hacia abajo, salvo redondeo bancario
 * documentado en cada función).
 */

export type Currency = 'CUP' | 'NEM' | 'CUPR';

export const CURRENCIES: readonly Currency[] = ['CUP', 'NEM', 'CUPR'];

export function isCurrency(value: unknown): value is Currency {
  return value === 'CUP' || value === 'NEM' || value === 'CUPR';
}

export function assertInteger(value: number, label = 'valor'): number {
  if (!Number.isSafeInteger(value)) {
    throw new RangeError(`${label} debe ser un entero seguro; recibido ${value}`);
  }
  return value;
}

export function assertNonNegative(value: number, label = 'valor'): number {
  assertInteger(value, label);
  if (value < 0) throw new RangeError(`${label} no puede ser negativo; recibido ${value}`);
  return value;
}

export function add(a: number, b: number): number {
  return assertInteger(assertInteger(a) + assertInteger(b), 'suma');
}

export function sub(a: number, b: number): number {
  return assertInteger(assertInteger(a) - assertInteger(b), 'resta');
}

export function clamp(value: number, min: number, max: number): number {
  assertInteger(min, 'mínimo');
  assertInteger(max, 'máximo');
  if (min > max) throw new RangeError(`rango inválido: ${min} > ${max}`);
  return Math.min(max, Math.max(min, assertInteger(value)));
}

/** Multiplica una cantidad entera por puntos básicos (1 bp = 0,01 %) y trunca. */
export function mulBp(amount: number, basisPoints: number): number {
  assertInteger(amount, 'importe');
  assertInteger(basisPoints, 'puntos básicos');
  const product = amount * basisPoints;
  if (!Number.isSafeInteger(product)) throw new RangeError('desbordamiento en mulBp');
  return Math.trunc(product / 10_000);
}

/** Aplica una tasa en puntos básicos con redondeo medio hacia arriba. */
export function applyRate(amount: number, basisPoints: number): number {
  assertInteger(amount, 'importe');
  assertInteger(basisPoints, 'puntos básicos');
  if (amount < 0 || basisPoints < 0) throw new RangeError('applyRate exige valores no negativos');
  const product = amount * basisPoints;
  if (!Number.isSafeInteger(product)) throw new RangeError('desbordamiento en applyRate');
  return Math.floor((product + 5_000) / 10_000);
}

/** Interés simple sobre saldo, en puntos básicos por periodo. */
export function simpleInterest(principal: number, basisPointsPerPeriod: number, periods: number): number {
  assertInteger(principal, 'principal');
  assertInteger(basisPointsPerPeriod, 'tasa');
  assertInteger(periods, 'periodos');
  if (principal < 0 || basisPointsPerPeriod < 0 || periods < 0) {
    throw new RangeError('simpleInterest exige valores no negativos');
  }
  return applyRate(principal, basisPointsPerPeriod * periods);
}

/**
 * Reparte un importe entero entre pesos enteros sin perder ni crear unidades.
 * Método del resto mayor: determinista y con sesgo acotado a 1 unidad menor.
 */
export function allocate(amount: number, weights: readonly number[]): number[] {
  assertInteger(amount, 'importe');
  if (amount < 0) throw new RangeError('allocate exige un importe no negativo');
  if (weights.length === 0) throw new RangeError('allocate exige al menos un peso');
  for (const weight of weights) {
    if (!Number.isSafeInteger(weight) || weight < 0) {
      throw new RangeError('los pesos deben ser enteros no negativos');
    }
  }
  const totalWeight = weights.reduce((acc, w) => acc + w, 0);
  if (totalWeight === 0) throw new RangeError('allocate exige peso total positivo');

  const base: number[] = [];
  const remainders: { index: number; remainder: number }[] = [];
  let assigned = 0;
  for (let i = 0; i < weights.length; i += 1) {
    const weight = weights[i] ?? 0;
    const numerator = amount * weight;
    if (!Number.isSafeInteger(numerator)) throw new RangeError('desbordamiento en allocate');
    const share = Math.floor(numerator / totalWeight);
    base.push(share);
    assigned += share;
    remainders.push({ index: i, remainder: numerator % totalWeight });
  }
  remainders.sort((a, b) => b.remainder - a.remainder || a.index - b.index);
  let leftover = amount - assigned;
  for (const entry of remainders) {
    if (leftover <= 0) break;
    base[entry.index] = (base[entry.index] ?? 0) + 1;
    leftover -= 1;
  }
  return base;
}

/** Formatea centavos de CUP como "1.234,56 CUP". */
export function formatCup(minor: number): string {
  assertInteger(minor, 'importe');
  const sign = minor < 0 ? '-' : '';
  const abs = Math.abs(minor);
  const whole = Math.trunc(abs / 100);
  const cents = abs % 100;
  const grouped = whole.toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  return `${sign}${grouped},${cents.toString().padStart(2, '0')} CUP`;
}

/** Formatea NEM entero como "12 NEM". */
export function formatNem(amount: number): string {
  assertInteger(amount, 'NEM');
  return `${amount.toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.')} NEM`;
}

/** Formatea CUP-R como "1.234,56 CUP-R". */
export function formatCupr(minor: number): string {
  return `${formatCup(minor).replace(/ CUP$/, '')} CUP-R`;
}

export function formatMoney(currency: Currency, amount: number): string {
  if (currency === 'CUP') return formatCup(amount);
  if (currency === 'NEM') return formatNem(amount);
  return formatCupr(amount);
}

/** Convierte "1234,56" o "1.234,56" a centavos. Rechaza más de dos decimales. */
export function parseCup(text: string): number {
  const normalized = text.trim().replace(/\s|CUP/gi, '').replace(/\./g, '').replace(',', '.');
  if (!/^-?\d+(\.\d{1,2})?$/.test(normalized)) {
    throw new Error(`importe CUP inválido: ${text}`);
  }
  const negative = normalized.startsWith('-');
  const [whole = '0', fraction = ''] = normalized.replace('-', '').split('.');
  const cents = Number(whole) * 100 + Number(fraction.padEnd(2, '0'));
  const result = negative ? -cents : cents;
  return assertInteger(result, 'importe CUP');
}

export function sum(values: readonly number[]): number {
  let total = 0;
  for (const value of values) total = add(total, value);
  return total;
}

export function maxOf(values: readonly number[]): number {
  if (values.length === 0) throw new RangeError('maxOf exige valores');
  let max = values[0] ?? 0;
  for (const value of values) if (value > max) max = value;
  return max;
}

export function minOf(values: readonly number[]): number {
  if (values.length === 0) throw new RangeError('minOf exige valores');
  let min = values[0] ?? 0;
  for (const value of values) if (value < min) min = value;
  return min;
}

/** Punto medio entero, sin float. */
export function midpoint(a: number, b: number): number {
  assertInteger(a);
  assertInteger(b);
  return Math.trunc((a + b) / 2);
}
