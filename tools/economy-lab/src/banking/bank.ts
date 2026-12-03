/**
 * Némesis Bank: depósitos, reservas, liquidez y crédito experimental.
 *
 * Simplificación declarada: el banco no crea dinero por préstamo. Todo préstamo
 * se fondea con el fondo de préstamos ya existente (dinero emitido y contabilizado),
 * de modo que el crédito no altera la oferta monetaria total. Esta elección evita
 * un modelo de reserva fraccionaria no aprobado y mantiene la conservación exacta.
 */

import { applyRate } from '../core/money.ts';
import type { BankConfig } from '../config.ts';

export interface Loan {
  readonly firmId: string;
  principal: number;
  outstanding: number;
  interestAccrued: number;
  arrears: number;
  readonly rateBpYear: number;
  readonly termDays: number;
  daysElapsed: number;
  status: 'current' | 'delinquent' | 'defaulted' | 'repaid';
}

export interface BankState {
  reserves: number;
  loanFund: number;
  income: number;
  readonly loans: Map<string, Loan>;
  deposits: number;
  savings: number;
  lastLiquidityRatioBp: number;
  loansIssued: number;
  loansRepaid: number;
  writeOffs: number;
  creditBlocked: number;
}

export function createBank(): BankState {
  return {
    reserves: 0,
    loanFund: 0,
    income: 0,
    loans: new Map(),
    deposits: 0,
    savings: 0,
    lastLiquidityRatioBp: 10_000,
    loansIssued: 0,
    loansRepaid: 0,
    writeOffs: 0,
    creditBlocked: 0,
  };
}

export function liquidityRatioBp(bank: BankState): number {
  if (bank.deposits <= 0) return 10_000;
  return Math.floor((bank.reserves * 10_000) / bank.deposits);
}

export interface LoanDecision {
  readonly approved: boolean;
  readonly principal: number;
  readonly reason?: string;
}

/**
 * Evalúa una solicitud con datos internos: flujo de caja diario, deuda vigente y
 * límites de exposición. Nunca usa NEM, provincia, popularidad ni variables sensibles.
 */
export function evaluateLoan(input: {
  readonly dailyCashFlow: number;
  readonly existingDebt: number;
  readonly fundAvailable: number;
  readonly config: BankConfig;
}): LoanDecision {
  if (!input.config.loansEnabled) return { approved: false, principal: 0, reason: 'loans_disabled' };
  if (input.dailyCashFlow <= 0) return { approved: false, principal: 0, reason: 'no_capacity' };
  const maxByIncome = Math.floor((input.dailyCashFlow * input.config.maxDebtToIncomeBp) / 10_000);
  const capacity = Math.max(0, maxByIncome - input.existingDebt);
  const principal = Math.min(capacity, input.fundAvailable, input.config.maxLoanCup);
  if (principal <= 0) return { approved: false, principal: 0, reason: 'limit_reached' };
  return { approved: true, principal };
}

export function accrueLoanInterest(loan: Loan): number {
  if (loan.status === 'repaid' || loan.status === 'defaulted') return 0;
  const daily = applyRate(loan.outstanding, Math.floor(loan.rateBpYear / 365));
  loan.interestAccrued += daily;
  loan.daysElapsed += 1;
  return daily;
}

export function classifyLoan(loan: Loan, graceDays = 30): void {
  if (loan.status === 'repaid') return;
  if (loan.outstanding <= 0) {
    loan.status = 'repaid';
    return;
  }
  if (loan.arrears <= 0) {
    loan.status = 'current';
    return;
  }
  const overdueRatio = loan.arrears / Math.max(1, loan.outstanding);
  if (overdueRatio > 0.5 || loan.daysElapsed > loan.termDays + graceDays) loan.status = 'defaulted';
  else loan.status = 'delinquent';
}

export function portfolioAtRiskBp(bank: BankState): number {
  let outstanding = 0;
  let atRisk = 0;
  for (const loan of bank.loans.values()) {
    if (loan.status === 'repaid') continue;
    outstanding += loan.outstanding;
    if (loan.status !== 'current') atRisk += loan.outstanding;
  }
  if (outstanding === 0) return 0;
  return Math.floor((atRisk * 10_000) / outstanding);
}

export function totalOutstanding(bank: BankState): number {
  let total = 0;
  for (const loan of bank.loans.values()) if (loan.status !== 'repaid') total += loan.outstanding;
  return total;
}
