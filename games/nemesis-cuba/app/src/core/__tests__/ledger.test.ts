import { describe, expect, it } from "vitest";
import { CUP, Ledger, LedgerError } from "../ledger";

function bank() {
  const ledger = new Ledger();
  ledger.addAccount({ id: "sys", label: "Emisión", kind: "system", currency: CUP, allowNegative: true });
  ledger.addAccount({ id: "player", label: "Jugador", kind: "player", currency: CUP, allowNegative: false });
  ledger.addAccount({ id: "market", label: "Mercado", kind: "institution", currency: CUP, allowNegative: false });
  ledger.post({
    id: "t0",
    idempotencyKey: "t0",
    type: "issue",
    memo: "Emisión inicial",
    at: 1_000,
    postings: [
      { accountId: "sys", amountMinor: -100_000 },
      { accountId: "player", amountMinor: 100_000 },
    ],
  });
  return ledger;
}

describe("libro mayor de doble partida", () => {
  it("deriva el saldo de los asientos", () => {
    const ledger = bank();
    expect(ledger.balanceOf("player")).toBe(100_000);
    expect(ledger.totalBalance()).toBe(0);
    expect(ledger.reconcile().ok).toBe(true);
  });

  it("rechaza transacciones descuadradas", () => {
    const ledger = bank();
    expect(() =>
      ledger.post({
        id: "bad",
        idempotencyKey: "bad",
        type: "transfer",
        memo: "Descuadre",
        at: 2_000,
        postings: [
          { accountId: "player", amountMinor: -1_000 },
          { accountId: "market", amountMinor: 900 },
        ],
      }),
    ).toThrow(LedgerError);
    expect(ledger.balanceOf("player")).toBe(100_000);
  });

  it("rechaza importes fraccionarios y monedas mezcladas", () => {
    const ledger = bank();
    expect(() =>
      ledger.post({
        id: "float",
        idempotencyKey: "float",
        type: "transfer",
        memo: "Coma flotante",
        at: 2_000,
        postings: [
          { accountId: "player", amountMinor: -10.5 },
          { accountId: "market", amountMinor: 10.5 },
        ],
      }),
    ).toThrow(LedgerError);
  });

  it("impide sobregirar cuentas de jugador", () => {
    const ledger = bank();
    expect(() =>
      ledger.post({
        id: "overdraft",
        idempotencyKey: "overdraft",
        type: "transfer",
        memo: "Sin saldo",
        at: 2_000,
        postings: [
          { accountId: "player", amountMinor: -200_000 },
          { accountId: "market", amountMinor: 200_000 },
        ],
      }),
    ).toThrow(LedgerError);
    expect(ledger.balanceOf("player")).toBe(100_000);
  });

  it("es idempotente por clave de operación", () => {
    const ledger = bank();
    ledger.post({
      id: "t1",
      idempotencyKey: "same-key",
      type: "transfer",
      memo: "Compra",
      at: 2_000,
      postings: [
        { accountId: "player", amountMinor: -5_000 },
        { accountId: "market", amountMinor: 5_000 },
      ],
    });
    expect(() =>
      ledger.post({
        id: "t2",
        idempotencyKey: "same-key",
        type: "transfer",
        memo: "Compra repetida",
        at: 3_000,
        postings: [
          { accountId: "player", amountMinor: -5_000 },
          { accountId: "market", amountMinor: 5_000 },
        ],
      }),
    ).toThrow(LedgerError);
    expect(ledger.balanceOf("player")).toBe(95_000);
  });
});
