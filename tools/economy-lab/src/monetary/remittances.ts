/**
 * Remesas virtuales: un sobre por hogar y ciclo, ventana absoluta de 30 minutos,
 * sin acumulación y con presupuesto externo finito.
 *
 * El ciclo no reinicia al reconectar ni al cambiar de sesión: se identifica por
 * índice de ciclo y la elegibilidad se guarda por hogar. Un segundo intento en el
 * mismo ciclo se rechaza y se cuenta, lo que permite probar multicuenta.
 */

export interface RemittanceState {
  cycleIndex: number;
  issuedAtMinute: number;
  expiresAtMinute: number;
  budgetRemaining: number;
  claimedThisCycle: number;
  rejectedDuplicates: number;
  missedWindows: number;
  expiredUnclaimed: number;
  totalPaid: number;
  budgetExhausted: boolean;
}

export function createRemittances(budgetCup: number): RemittanceState {
  return {
    cycleIndex: 0,
    issuedAtMinute: 0,
    expiresAtMinute: 0,
    budgetRemaining: budgetCup,
    claimedThisCycle: 0,
    rejectedDuplicates: 0,
    missedWindows: 0,
    expiredUnclaimed: 0,
    totalPaid: 0,
    budgetExhausted: false,
  };
}

export function cycleIndexAt(minute: number, cycleMinutes: number): number {
  if (cycleMinutes <= 0) throw new RangeError('ciclo inválido');
  return Math.floor(minute / cycleMinutes);
}

export interface ClaimDecision {
  readonly granted: boolean;
  readonly amount: number;
  readonly reason?: 'duplicate_cycle' | 'outside_window' | 'budget_exhausted' | 'inactive';
}

export interface ClaimInput {
  readonly state: RemittanceState;
  readonly minute: number;
  readonly windowMinutes: number;
  readonly amount: number;
  readonly householdLastCycle: number;
  readonly currentCycle: number;
  readonly budgetAvailable: number;
  readonly active: boolean;
}

/**
 * Resuelve una recogida. `budgetAvailable` es el saldo real de la cuenta externa;
 * nunca se acredita más de lo presupuestado.
 */
export function claimRemittance(input: ClaimInput): ClaimDecision {
  if (!input.active) return { granted: false, amount: 0, reason: 'inactive' };
  if (input.householdLastCycle === input.currentCycle) {
    return { granted: false, amount: 0, reason: 'duplicate_cycle' };
  }
  const withinWindow =
    input.minute >= input.state.issuedAtMinute && input.minute <= input.state.expiresAtMinute;
  if (!withinWindow) return { granted: false, amount: 0, reason: 'outside_window' };
  if (input.budgetAvailable < input.amount) return { granted: false, amount: 0, reason: 'budget_exhausted' };
  void input.windowMinutes;
  return { granted: true, amount: input.amount };
}

/** Cierra una ventana: lo no recogido se pierde, no se acumula. */
export function closeWindow(state: RemittanceState, eligibleUnclaimed: number): void {
  state.expiredUnclaimed += eligibleUnclaimed;
  state.claimedThisCycle = 0;
}

export function openCycle(state: RemittanceState, cycleIndex: number, issuedAtMinute: number, windowMinutes: number): void {
  state.cycleIndex = cycleIndex;
  state.issuedAtMinute = issuedAtMinute;
  state.expiresAtMinute = issuedAtMinute + windowMinutes;
  state.claimedThisCycle = 0;
}

/** Remesa efectiva con multiplicador de escenario, acotada al presupuesto. */
export function effectiveRemittance(amount: number, multiplierBp: number, budgetRemaining: number): number {
  const scaled = Math.max(0, Math.floor((amount * multiplierBp) / 10_000));
  return Math.min(scaled, Math.max(0, budgetRemaining));
}
