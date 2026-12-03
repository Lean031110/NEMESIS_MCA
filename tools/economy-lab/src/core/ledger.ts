/**
 * Libro mayor de doble partida, append-only, multi-moneda.
 *
 * Convención: cada cuenta tiene un saldo entero con signo. Un asiento positivo
 * aumenta el saldo de la cuenta y uno negativo lo reduce. Para cada transacción,
 * la suma de asientos de su moneda debe ser exactamente cero. Los saldos son
 * proyecciones del libro: no existe una operación que los edite directamente.
 *
 * Las cuentas marcadas `allowNegative` representan contrapartidas de emisión,
 * cuentas puente o cuentas externas presupuestadas. Las carteras de hogares,
 * empresas y Tesorería no pueden quedar negativas: si no hay fondos, la operación
 * se rechaza y el motor debe registrar la carencia (impago, despido, recorte).
 */

import { assertInteger, isCurrency, type Currency } from './money.ts';

export type AccountKind =
  | 'wallet'
  | 'savings'
  | 'institution'
  | 'issuance'
  | 'clearing'
  | 'receivable'
  | 'payable'
  | 'external';

export type HolderType = 'household' | 'firm' | 'treasury' | 'bank' | 'central-bank' | 'system' | 'external';

export interface Account {
  readonly id: string;
  readonly currency: Currency;
  readonly kind: AccountKind;
  readonly holder: HolderType;
  readonly label: string;
  readonly allowNegative: boolean;
  readonly tags: readonly string[];
}

export interface PostingLine {
  readonly account: string;
  readonly amount: number;
}

export interface Entry {
  readonly transactionId: string;
  readonly seq: number;
  readonly atMinute: number;
  readonly currency: Currency;
  readonly reason: string;
  readonly lines: readonly { account: string; amount: number; balanceAfter: number }[];
  readonly meta: Readonly<Record<string, string | number | boolean>>;
}

export interface TransactionInput {
  readonly id?: string;
  readonly atMinute: number;
  readonly currency: Currency;
  readonly reason: string;
  readonly lines: readonly PostingLine[];
  readonly meta?: Readonly<Record<string, string | number | boolean>>;
}

export class LedgerError extends Error {}

export class Ledger {
  #accounts = new Map<string, Account>();
  #balances = new Map<string, number>();
  #entries: Entry[] = [];
  #byId = new Map<string, Entry>();
  #seq = 0;

  constructor(currencyAccounts: readonly Account[]) {
    for (const account of currencyAccounts) this.openAccount(account);
  }

  openAccount(account: Account): void {
    if (this.#accounts.has(account.id)) throw new LedgerError(`cuenta duplicada: ${account.id}`);
    if (!isCurrency(account.currency)) throw new LedgerError(`moneda inválida en ${account.id}`);
    this.#accounts.set(account.id, account);
    this.#balances.set(account.id, 0);
  }

  hasAccount(id: string): boolean {
    return this.#accounts.has(id);
  }

  account(id: string): Account {
    const account = this.#accounts.get(id);
    if (!account) throw new LedgerError(`cuenta desconocida: ${id}`);
    return account;
  }

  accounts(): Account[] {
    return [...this.#accounts.values()];
  }

  balance(id: string): number {
    const value = this.#balances.get(id);
    if (value === undefined) throw new LedgerError(`cuenta desconocida: ${id}`);
    return value;
  }

  totalFor(currency: Currency): number {
    let total = 0;
    for (const [id, balance] of this.#balances) {
      if (this.account(id).currency === currency) total += balance;
    }
    return total;
  }

  /** Suma de saldos de cuentas que cumplen el predicado. */
  sumWhere(currency: Currency, predicate: (account: Account, balance: number) => boolean): number {
    let total = 0;
    for (const [id, balance] of this.#balances) {
      const account = this.account(id);
      if (account.currency === currency && predicate(account, balance)) total += balance;
    }
    return total;
  }

  balancesFor(currency: Currency, holder: HolderType): Map<string, number> {
    const result = new Map<string, number>();
    for (const [id, balance] of this.#balances) {
      const account = this.account(id);
      if (account.currency === currency && account.holder === holder) result.set(id, balance);
    }
    return result;
  }

  post(input: TransactionInput): Entry {
    if (!isCurrency(input.currency)) throw new LedgerError(`moneda inválida: ${String(input.currency)}`);
    assertInteger(input.atMinute, 'atMinute');
    if (!Number.isInteger(input.atMinute) || input.atMinute < 0) {
      throw new LedgerError(`atMinute debe ser entero no negativo: ${input.atMinute}`);
    }
    if (input.lines.length < 2) throw new LedgerError('una transacción exige al menos dos asientos');

    const id = input.id ?? `tx-${this.#seq + 1}`;
    const existing = this.#byId.get(id);
    if (existing) {
      const same =
        existing.currency === input.currency &&
        existing.reason === input.reason &&
        existing.lines.length === input.lines.length &&
        existing.lines.every((line, index) => {
          const other = input.lines[index];
          return other !== undefined && other.account === line.account && other.amount === line.amount;
        });
      if (!same) throw new LedgerError(`clave de idempotencia reutilizada con otro contenido: ${id}`);
      return existing;
    }

    const merged = new Map<string, number>();
    let total = 0;
    for (const line of input.lines) {
      assertInteger(line.amount, `asiento ${line.account}`);
      if (line.amount === 0) continue;
      const account = this.account(line.account);
      if (account.currency !== input.currency) {
        throw new LedgerError(
          `mezcla de monedas: cuenta ${line.account} es ${account.currency}, transacción ${input.currency}`,
        );
      }
      merged.set(line.account, (merged.get(line.account) ?? 0) + line.amount);
      total += line.amount;
    }
    if (total !== 0) throw new LedgerError(`transacción descuadrada en ${input.currency}: ${total}`);

    const provisional: { account: string; amount: number; balanceAfter: number }[] = [];
    for (const [accountId, amount] of merged) {
      if (amount === 0) continue;
      const account = this.account(accountId);
      const next = this.balance(accountId) + amount;
      if (!Number.isSafeInteger(next)) throw new LedgerError(`desbordamiento de saldo en ${accountId}`);
      if (next < 0 && !account.allowNegative) {
        throw new LedgerError(`saldo insuficiente en ${accountId}: ${next} ${account.currency}`);
      }
      provisional.push({ account: accountId, amount, balanceAfter: next });
    }
    if (provisional.length === 0) throw new LedgerError('transacción sin efecto contable');

    for (const line of provisional) this.#balances.set(line.account, line.balanceAfter);
    this.#seq += 1;
    const entry: Entry = {
      transactionId: id,
      seq: this.#seq,
      atMinute: input.atMinute,
      currency: input.currency,
      reason: input.reason,
      lines: provisional,
      meta: input.meta ?? {},
    };
    this.#entries.push(entry);
    this.#byId.set(id, entry);
    this.#checkConservation();
    return entry;
  }

  /** Intenta publicar; devuelve null si falta saldo o la transacción es inválida. */
  tryPost(input: TransactionInput): Entry | null {
    try {
      return this.post(input);
    } catch (error) {
      if (error instanceof LedgerError) return null;
      throw error;
    }
  }

  /** Asiento compensatorio: nunca se borra ni se edita el original. */
  reverse(transactionId: string, reason: string, atMinute: number): Entry {
    const original = this.#byId.get(transactionId);
    if (!original) throw new LedgerError(`transacción desconocida: ${transactionId}`);
    if (original.reason.startsWith('reversal:')) throw new LedgerError('no se revierte un reverso');
    return this.post({
      id: `reversal-${original.transactionId}`,
      atMinute,
      currency: original.currency,
      reason: `reversal:${reason}`,
      lines: original.lines.map((line) => ({ account: line.account, amount: -line.amount })),
      meta: { reverses: original.transactionId },
    });
  }

  entries(): readonly Entry[] {
    return this.#entries;
  }

  entriesFor(accountId: string): Entry[] {
    return this.#entries.filter((entry) => entry.lines.some((line) => line.account === accountId));
  }

  /** Cuadre global: por moneda, la suma de todos los saldos es cero. */
  isBalanced(): boolean {
    return (['CUP', 'NEM', 'CUPR'] as const).every((currency) => this.totalFor(currency) === 0);
  }

  /** Suma de movimientos de una cuenta filtrados por motivo. */
  flowFor(accountId: string, predicate: (entry: Entry) => boolean = () => true): number {
    let total = 0;
    for (const entry of this.#entries) {
      if (!predicate(entry)) continue;
      for (const line of entry.lines) if (line.account === accountId) total += line.amount;
    }
    return total;
  }

  /** Agrupa los movimientos de una cuenta por motivo (fuentes/sumideros). */
  flowsByReason(accountId: string): Map<string, number> {
    const result = new Map<string, number>();
    for (const entry of this.#entries) {
      for (const line of entry.lines) {
        if (line.account !== accountId) continue;
        result.set(entry.reason, (result.get(entry.reason) ?? 0) + line.amount);
      }
    }
    return result;
  }

  #checkConservation(): void {
    if (!this.isBalanced()) {
      throw new LedgerError('el libro dejó de cuadrar; se rechaza el estado inconsistente');
    }
  }
}
