/**
 * Dinero y libro mayor de NÉMESIS CUBA (prototipo).
 *
 * Reglas:
 * - Todo importe es un entero en unidades menores (centavos de CUP). Nunca coma flotante.
 * - Cada transacción es de doble partida: la suma firmada de sus asientos es cero.
 * - El saldo no se edita: se deriva de los asientos.
 * - Cada transacción exige una clave de idempotencia única.
 */

export type CurrencyCode = "CUP" | "NEM" | "CUP-R";

export const CUP: CurrencyCode = "CUP";

export type AccountKind = "system" | "player" | "institution" | "business";

export interface LedgerAccount {
  id: string;
  label: string;
  kind: AccountKind;
  currency: CurrencyCode;
  /** Solo las cuentas de sistema/emisión pueden quedar en negativo. */
  allowNegative: boolean;
}

export interface Posting {
  accountId: string;
  /** Positivo = cargo (entrada), negativo = abono (salida). La suma debe ser 0. */
  amountMinor: number;
}

export interface LedgerTransaction {
  id: string;
  idempotencyKey: string;
  type: string;
  memo: string;
  at: number;
  postings: Posting[];
}

export interface LedgerSnapshot {
  accounts: LedgerAccount[];
  transactions: LedgerTransaction[];
}

export class LedgerError extends Error {}

export class Ledger {
  private accounts = new Map<string, LedgerAccount>();
  private transactions: LedgerTransaction[] = [];
  private keys = new Set<string>();

  constructor(snapshot?: LedgerSnapshot) {
    if (snapshot) {
      for (const account of snapshot.accounts) this.accounts.set(account.id, account);
      for (const tx of snapshot.transactions) {
        this.transactions.push(tx);
        this.keys.add(tx.idempotencyKey);
      }
    }
  }

  addAccount(account: LedgerAccount): void {
    if (this.accounts.has(account.id)) return;
    this.accounts.set(account.id, account);
  }

  getAccount(id: string): LedgerAccount {
    const account = this.accounts.get(id);
    if (!account) throw new LedgerError(`Cuenta contable desconocida: ${id}`);
    return account;
  }

  hasAccount(id: string): boolean {
    return this.accounts.has(id);
  }

  /** Saldo derivado de los asientos. */
  balanceOf(accountId: string): number {
    let total = 0;
    for (const tx of this.transactions) {
      for (const posting of tx.postings) {
        if (posting.accountId === accountId) total += posting.amountMinor;
      }
    }
    return total;
  }

  listTransactions(accountId?: string): LedgerTransaction[] {
    if (!accountId) return [...this.transactions];
    return this.transactions.filter((tx) =>
      tx.postings.some((posting) => posting.accountId === accountId),
    );
  }

  /** Registra una transacción validada. Devuelve la transacción confirmada. */
  post(input: {
    id: string;
    idempotencyKey: string;
    type: string;
    memo: string;
    at: number;
    postings: Posting[];
  }): LedgerTransaction {
    if (this.keys.has(input.idempotencyKey)) {
      throw new LedgerError(`Operación duplicada: ${input.idempotencyKey}`);
    }
    if (!Number.isInteger(input.at) || input.at <= 0) {
      throw new LedgerError("Instante inválido");
    }
    if (input.postings.length < 2) {
      throw new LedgerError("Una transacción necesita al menos dos asientos");
    }

    const currencies = new Set<CurrencyCode>();
    let sum = 0;
    for (const posting of input.postings) {
      if (!Number.isInteger(posting.amountMinor) || posting.amountMinor === 0) {
        throw new LedgerError("Importe inválido: se exigen enteros distintos de cero");
      }
      const account = this.getAccount(posting.accountId);
      currencies.add(account.currency);
      sum += posting.amountMinor;
    }
    if (currencies.size !== 1) throw new LedgerError("Monedas mezcladas en una transacción");
    if (sum !== 0) throw new LedgerError("La transacción no cuadra: la suma debe ser cero");

    // Comprobación de sobregiro tras aplicar los asientos.
    const result = new Map<string, number>();
    for (const posting of input.postings) {
      result.set(posting.accountId, (result.get(posting.accountId) ?? 0) + posting.amountMinor);
    }
    for (const [accountId, delta] of result) {
      const account = this.getAccount(accountId);
      if (!account.allowNegative && this.balanceOf(accountId) + delta < 0) {
        throw new LedgerError(`Saldo insuficiente en ${account.label}`);
      }
    }

    const tx: LedgerTransaction = { ...input, postings: input.postings.map((p) => ({ ...p })) };
    this.transactions.push(tx);
    this.keys.add(input.idempotencyKey);
    return tx;
  }

  /** Conciliación: toda transacción debe sumar cero. */
  reconcile(): { ok: boolean; errors: string[] } {
    const errors: string[] = [];
    for (const tx of this.transactions) {
      const sum = tx.postings.reduce((acc, posting) => acc + posting.amountMinor, 0);
      if (sum !== 0) errors.push(`Transacción ${tx.id} descuadrada (${sum})`);
    }
    return { ok: errors.length === 0, errors };
  }

  totalBalance(): number {
    let total = 0;
    for (const account of this.accounts.values()) total += this.balanceOf(account.id);
    return total;
  }

  snapshot(): LedgerSnapshot {
    return {
      accounts: [...this.accounts.values()],
      transactions: this.transactions.map((tx) => ({
        ...tx,
        postings: tx.postings.map((posting) => ({ ...posting })),
      })),
    };
  }
}
