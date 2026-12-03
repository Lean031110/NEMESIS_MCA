/**
 * CADECA: conversión unidireccional NEM → CUP-R y catálogo restringido.
 *
 * Se aplican tres barreras independientes:
 * 1. Solo existe NEM → CUP-R; no hay ruta CUP-R → CUP ni CUP-R → NEM.
 * 2. CUP-R solo compra categorías cosméticas/no comerciables/ocio opcional.
 * 3. La conversión no toca ninguna cuenta CUP: ocurre en libros separados.
 */

import { applyRate } from '../core/money.ts';

export type CuprCategory =
  | 'cosmetic'
  | 'decor'
  | 'theme'
  | 'emote'
  | 'collectible_non_tradeable'
  | 'optional_entertainment'
  | 'transport'
  | 'food'
  | 'energy'
  | 'housing'
  | 'savings'
  | 'loan'
  | 'inventory'
  | 'production'
  | 'advertising'
  | 'votes'
  | 'employment';

export const ALLOWED_CUPR_CATEGORIES: readonly CuprCategory[] = [
  'cosmetic',
  'decor',
  'theme',
  'emote',
  'collectible_non_tradeable',
  'optional_entertainment',
];

export function isAllowedCuprCategory(category: CuprCategory): boolean {
  return ALLOWED_CUPR_CATEGORIES.includes(category);
}

export class CuprPolicyError extends Error {}

export interface ExchangeQuote {
  readonly nemSpent: number;
  readonly grossCupr: number;
  readonly feeCupr: number;
  readonly netCupr: number;
  readonly rateCup: number;
  readonly spreadBp: number;
}

/** Cotización visible: bruto = NEM × tasa; neto = bruto − spread publicado. */
export function quoteExchange(nemAmount: number, rateCup: number, spreadBp: number): ExchangeQuote {
  if (!Number.isSafeInteger(nemAmount) || nemAmount <= 0) throw new CuprPolicyError('cantidad NEM inválida');
  if (!Number.isSafeInteger(rateCup) || rateCup <= 0) throw new CuprPolicyError('tasa inválida');
  if (spreadBp < 0 || spreadBp > 10_000) throw new CuprPolicyError('spread inválido');
  const gross = nemAmount * rateCup;
  if (!Number.isSafeInteger(gross)) throw new CuprPolicyError('desbordamiento en conversión');
  const fee = applyRate(gross, spreadBp);
  return { nemSpent: nemAmount, grossCupr: gross, feeCupr: fee, netCupr: gross - fee, rateCup, spreadBp };
}

/**
 * Verifica que una compra CUP-R no sustituya un gasto CUP. Se rechaza cualquier
 * categoría que libere CUP o financiación productiva, aunque el ítem sea cosmético.
 */
export function assertCuprPurchaseAllowed(category: CuprCategory, substitutesCupExpense: boolean): void {
  if (!isAllowedCuprCategory(category)) {
    throw new CuprPolicyError(`categoría CUP-R no autorizada: ${category}`);
  }
  if (substitutesCupExpense) {
    throw new CuprPolicyError('ventaja económica indirecta: la compra sustituye un gasto CUP');
  }
}

/** Prueba negativa: no existe operación CUP-R → CUP. */
export function rejectCuprToCup(): never {
  throw new CuprPolicyError('CUP-R no puede convertirse en CUP libre, transferirse ni retirarse');
}

/**
 * Detector de rutas indirectas: dado un ítem y sus efectos declarados, marca
 * cualquier efecto que altere dinero, producción, energía, transporte o acceso.
 */
export interface PremiumItemEffects {
  readonly category: CuprCategory;
  readonly grantsCup: boolean;
  readonly grantsNem: boolean;
  readonly grantsIncome: boolean;
  readonly grantsInventory: boolean;
  readonly grantsProductionBonusBp: number;
  readonly grantsSpeedBonusBp: number;
  readonly grantsEnergy: boolean;
  readonly grantsJobAccess: boolean;
  readonly grantsVoteWeight: boolean;
  readonly grantsAdvertisingReach: boolean;
  readonly tradable: boolean;
}

export interface FairnessVerdict {
  readonly safe: boolean;
  readonly violations: string[];
}

export function auditPremiumItem(effects: PremiumItemEffects): FairnessVerdict {
  const violations: string[] = [];
  if (!isAllowedCuprCategory(effects.category)) violations.push(`categoría no permitida: ${effects.category}`);
  if (effects.grantsCup) violations.push('concede CUP');
  if (effects.grantsNem) violations.push('concede NEM');
  if (effects.grantsIncome) violations.push('genera renta');
  if (effects.grantsInventory) violations.push('concede inventario');
  if (effects.grantsProductionBonusBp > 0) violations.push('bonifica producción');
  if (effects.grantsSpeedBonusBp > 0) violations.push('bonifica velocidad económica');
  if (effects.grantsEnergy) violations.push('concede energía');
  if (effects.grantsJobAccess) violations.push('concede empleo');
  if (effects.grantsVoteWeight) violations.push('concede peso de voto');
  if (effects.grantsAdvertisingReach) violations.push('concede alcance comercial');
  if (effects.tradable) violations.push('es comerciable');
  return { safe: violations.length === 0, violations };
}
