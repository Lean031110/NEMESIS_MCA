/**
 * Núcleo de simulación de NÉMESIS CUBA (prototipo local).
 *
 * Es lógica pura de dominio, independiente del renderizador: podría ejecutarse
 * en un servidor autoritativo sin cambios de contrato. En este prototipo corre
 * en el navegador porque todavía no existe backend desplegado; por eso la
 * interfaz lo etiqueta como "prototipo local".
 *
 * Dinero: siempre enteros en centavos de CUP a través del libro mayor.
 * Tiempo: instantes UTC; presentación America/Havana.
 */

import { CUP, Ledger, LedgerError, type LedgerSnapshot } from "./ledger";
import {
  TERRITORIES,
  buildDistrict,
  fareTo,
  getTerritory,
  travelSeconds,
  type Building,
  type District,
} from "./geo";
import { getJob, type Job } from "./jobs";
import { formatDuration, havanaDayKey } from "./clock";

export const START_GRANT_MINOR = 80_000; // 800,00 CUP de asignación inicial de prueba
export const TREASURY_ENDOWMENT_MINOR = 20_000_000; // 200.000,00 CUP de fondo de prueba
export const FOOD_COST_MINOR = 8_000; // 80,00 CUP
export const SIESTA_SECONDS = 30;

const WALK_DRAIN_PER_SECOND = 0.06;
const IDLE_DRAIN_PER_SECOND = 0.0035;
const MOOD_DRAIN_PER_SECOND = 0.0015;
const INTERACT_RADIUS_TILES = 2.4;
const OFFLINE_CAP_MS = 8 * 60 * 60 * 1000;

export const PLAYER_ACCOUNT = "acct:player:me";
export const TREASURY_ACCOUNT = "acct:treasury";
export const EMISSION_ACCOUNT = "acct:emission";
export const MARKET_ACCOUNT = "acct:market";
export const TRANSPORT_ACCOUNT = "acct:transport";

export interface LogEntry {
  id: string;
  at: number;
  text: string;
  kind: "info" | "money" | "work" | "travel" | "rest";
}

export interface PlayerState {
  username: string;
  originTerritoryId: string;
  territoryId: string;
  position: { x: number; y: number };
  energy: number;
  mood: number;
  health: number;
  jobId: string | null;
  shift: { jobId: string; startedAt: number; endsAt: number } | null;
  siesta: { startedAt: number; endsAt: number } | null;
  travel: { toTerritoryId: string; startedAt: number; endsAt: number } | null;
  sleepUses: number;
  siestaUses: number;
  dayKey: string;
}

export interface GameFlags {
  bankVisited: boolean;
  employed: boolean;
  worked: boolean;
  traveled: boolean;
}

export interface GameState {
  version: 1;
  createdAt: number;
  now: number;
  player: PlayerState;
  flags: GameFlags;
  ledger: LedgerSnapshot;
  log: LogEntry[];
  stats: { shifts: number; trips: number };
}

export interface ActionResult {
  ok: boolean;
  message: string;
}

const START_FLAGS: GameFlags = {
  bankVisited: false,
  employed: false,
  worked: false,
  traveled: false,
};

export class GameWorld {
  private state: GameState;
  private ledger: Ledger;
  private districts = new Map<string, District>();

  private constructor(state: GameState) {
    this.state = state;
    this.ledger = new Ledger(state.ledger);
  }

  static create(username: string, territoryId: string, now: number): GameWorld {
    const territory = getTerritory(territoryId);
    const district = buildDistrict(territoryId);
    const id = `acct:player:me`;

    const ledger = new Ledger();
    ledger.addAccount({
      id: EMISSION_ACCOUNT,
      label: "Emisión monetaria (sistema)",
      kind: "system",
      currency: CUP,
      allowNegative: true,
    });
    ledger.addAccount({
      id: TREASURY_ACCOUNT,
      label: "Tesorería del Estado",
      kind: "institution",
      currency: CUP,
      allowNegative: false,
    });
    ledger.addAccount({
      id: MARKET_ACCOUNT,
      label: "Mercado y bodegas estatales",
      kind: "institution",
      currency: CUP,
      allowNegative: false,
    });
    ledger.addAccount({
      id: TRANSPORT_ACCOUNT,
      label: "Operador de transporte",
      kind: "institution",
      currency: CUP,
      allowNegative: false,
    });
    ledger.addAccount({
      id,
      label: `Cuenta CUP de ${username}`,
      kind: "player",
      currency: CUP,
      allowNegative: false,
    });

    ledger.post({
      id: `opening:treasury`,
      idempotencyKey: `opening:treasury:${territory.id}`,
      type: "monetary_issue",
      memo: "Dotación inicial de la Tesorería (prototipo)",
      at: now,
      postings: [
        { accountId: EMISSION_ACCOUNT, amountMinor: -TREASURY_ENDOWMENT_MINOR },
        { accountId: TREASURY_ACCOUNT, amountMinor: TREASURY_ENDOWMENT_MINOR },
      ],
    });

    ledger.post({
      id: `opening:grant`,
      idempotencyKey: `opening:grant:${territory.id}`,
      type: "start_grant",
      memo: "Paquete inicial de llegada",
      at: now,
      postings: [
        { accountId: TREASURY_ACCOUNT, amountMinor: -START_GRANT_MINOR },
        { accountId: id, amountMinor: START_GRANT_MINOR },
      ],
    });

    const state: GameState = {
      version: 1,
      createdAt: now,
      now,
      player: {
        username,
        originTerritoryId: territory.id,
        territoryId: territory.id,
        position: { ...district.spawn },
        energy: 100,
        mood: 78,
        health: 100,
        jobId: null,
        shift: null,
        siesta: null,
        travel: null,
        sleepUses: 0,
        siestaUses: 0,
        dayKey: havanaDayKey(now),
      },
      flags: { ...START_FLAGS },
      ledger: ledger.snapshot(),
      log: [
        {
          id: "log-0",
          at: now,
          kind: "info",
          text: `Llegaste a ${territory.capital}. Tienes ${formatCup(START_GRANT_MINOR)} de asignación inicial.`,
        },
      ],
      stats: { shifts: 0, trips: 0 },
    };

    const world = new GameWorld(state);
    world.districts.set(territoryId, district);
    return world;
  }

  static fromState(state: GameState): GameWorld {
    return new GameWorld(state);
  }

  get snapshot(): GameState {
    return JSON.parse(JSON.stringify(this.state)) as GameState;
  }

  get player(): PlayerState {
    return this.state.player;
  }

  get flags(): GameFlags {
    return this.state.flags;
  }

  get log(): LogEntry[] {
    return [...this.state.log].reverse();
  }

  get balanceMinor(): number {
    return this.ledger.balanceOf(PLAYER_ACCOUNT);
  }

  get transactions() {
    return [...this.ledger.listTransactions(PLAYER_ACCOUNT)].reverse();
  }

  get stats() {
    return { ...this.state.stats };
  }

  get district(): District {
    const cached = this.districts.get(this.state.player.territoryId);
    if (cached) return cached;
    const district = buildDistrict(this.state.player.territoryId);
    this.districts.set(this.state.player.territoryId, district);
    return district;
  }

  get territory() {
    return getTerritory(this.state.player.territoryId);
  }

  get job(): Job | null {
    return this.state.player.jobId ? getJob(this.state.player.jobId) ?? null : null;
  }

  isNear(type: Building["type"]): Building | null {
    const { position } = this.state.player;
    let best: Building | null = null;
    let bestDistance = INTERACT_RADIUS_TILES;
    for (const building of this.district.buildings) {
      if (building.type !== type) continue;
      const dx = building.door.x + 0.5 - position.x;
      const dy = building.door.y + 0.5 - position.y;
      const distance = Math.sqrt(dx * dx + dy * dy);
      if (distance < bestDistance) {
        best = building;
        bestDistance = distance;
      }
    }
    return best;
  }

  nearestBuilding(): Building | null {
    const { position } = this.state.player;
    let best: Building | null = null;
    let bestDistance = INTERACT_RADIUS_TILES;
    for (const building of this.district.buildings) {
      const dx = building.door.x + 0.5 - position.x;
      const dy = building.door.y + 0.5 - position.y;
      const distance = Math.sqrt(dx * dx + dy * dy);
      if (distance < bestDistance) {
        best = building;
        bestDistance = distance;
      }
    }
    return best;
  }

  // ---------------------------------------------------------------- tiempo

  /** Avanza el mundo hasta `now`. Idempotente: atrasar el reloj no cambia nada. */
  tick(now: number): void {
    if (!Number.isFinite(now) || now <= this.state.now) return;
    const start = this.state.now;
    this.state.now = now;

    const seconds = (now - start) / 1000;
    this.decay(seconds);

    this.resetDayIfNeeded();

    // Resolver eventos que vencen en orden.
    for (let guard = 0; guard < 8; guard += 1) {
      const player = this.state.player;
      const events: Array<{ at: number; run: () => void }> = [];
      if (player.siesta && player.siesta.endsAt <= now) {
        const siesta = player.siesta;
        events.push({ at: siesta.endsAt, run: () => this.finishSiesta(siesta.endsAt) });
      }
      if (player.shift && player.shift.endsAt <= now) {
        const shift = player.shift;
        events.push({ at: shift.endsAt, run: () => this.finishShift(shift.endsAt) });
      }
      if (player.travel && player.travel.endsAt <= now) {
        const travel = player.travel;
        events.push({ at: travel.endsAt, run: () => this.finishTravel(travel.endsAt) });
      }
      if (events.length === 0) break;
      events.sort((a, b) => a.at - b.at);
      events[0].run();
    }
  }

  /** Progreso permitido al volver a abrir el juego; nunca simula días enteros. */
  applyOfflineProgress(now: number): void {
    const capped = Math.min(now, this.state.now + OFFLINE_CAP_MS);
    this.tick(capped);
    if (now > capped) this.state.now = now;
  }

  private decay(seconds: number): void {
    const player = this.state.player;
    if (player.travel) return;
    const resting = player.siesta ? true : false;
    const rate = resting ? 0 : IDLE_DRAIN_PER_SECOND;
    player.energy = clamp(player.energy - rate * seconds, 0, 100);
    player.mood = clamp(player.mood - MOOD_DRAIN_PER_SECOND * seconds, 0, 100);
  }

  private resetDayIfNeeded(): void {
    const dayKey = havanaDayKey(this.state.now);
    if (dayKey === this.state.player.dayKey) return;
    this.state.player.dayKey = dayKey;
    this.state.player.sleepUses = 0;
    this.state.player.siestaUses = 0;
  }

  // ------------------------------------------------------------- movimiento

  /** Devuelve true si el personaje se movió. Aplica colisión y gasto de energía. */
  move(dx: number, dy: number, dtSeconds: number): boolean {
    const player = this.state.player;
    if (player.shift || player.travel || player.siesta) return false;
    if (player.energy <= 0) return false;

    const length = Math.hypot(dx, dy);
    if (length === 0) return false;
    const speed = 3.1; // casillas por segundo
    const stepX = (dx / length) * speed * dtSeconds;
    const stepY = (dy / length) * speed * dtSeconds;

    let moved = false;
    const nextX = player.position.x + stepX;
    if (!this.blocked(nextX, player.position.y)) {
      player.position.x = clamp(nextX, 0.4, 43.6);
      moved = true;
    }
    const nextY = player.position.y + stepY;
    if (!this.blocked(player.position.x, nextY)) {
      player.position.y = clamp(nextY, 0.4, 29.6);
      moved = true;
    }

    if (moved) {
      player.energy = clamp(player.energy - WALK_DRAIN_PER_SECOND * dtSeconds, 0, 100);
    }
    return moved;
  }

  private blocked(x: number, y: number): boolean {
    const tx = Math.floor(x);
    const ty = Math.floor(y);
    const { tiles, solid } = this.district;
    if (ty < 0 || ty >= tiles.length || tx < 0 || tx >= tiles[0].length) return true;
    return solid[ty][tx];
  }

  // ---------------------------------------------------------------- acciones

  markBankVisited(): void {
    this.state.flags.bankVisited = true;
  }

  applyForJob(jobId: string, now: number): ActionResult {
    this.tick(now);
    if (!this.isNear("empleo")) {
      return { ok: false, message: "Debes estar en el Órgano de Trabajo para solicitar empleo." };
    }
    const job = getJob(jobId);
    if (!job) return { ok: false, message: "Ese puesto ya no está disponible." };
    if (this.state.player.jobId === job.id) {
      return { ok: false, message: "Ya tienes ese puesto." };
    }
    if (this.state.player.energy < 10) {
      return { ok: false, message: "Necesitas más energía para empezar a trabajar." };
    }
    this.state.player.jobId = job.id;
    this.state.flags.employed = true;
    this.pushLog(now, "work", `Firmaste el contrato de ${job.title} en ${job.employer}.`);
    return { ok: true, message: `Contrato firmado: ${job.title}.` };
  }

  startShift(now: number): ActionResult {
    this.tick(now);
    const player = this.state.player;
    const job = this.job;
    if (!job) return { ok: false, message: "Primero consigue empleo en el Órgano de Trabajo." };
    if (player.shift) return { ok: false, message: "Ya tienes un turno en curso." };
    if (player.travel) return { ok: false, message: "No puedes trabajar mientras viajas." };
    if (!this.isNear(job.workplace)) {
      return { ok: false, message: `Tu turno es en: ${workplaceLabel(job)}.` };
    }
    if (player.energy < job.energyCost) {
      return { ok: false, message: "No tienes energía suficiente para el turno." };
    }

    player.energy = clamp(player.energy - job.energyCost, 0, 100);
    player.shift = {
      jobId: job.id,
      startedAt: now,
      endsAt: now + job.durationSeconds * 1000,
    };
    this.pushLog(now, "work", `Empezaste un turno de ${job.title}.`);
    return { ok: true, message: `Turno iniciado (${job.durationSeconds} s de prototipo).` };
  }

  private finishShift(at: number): void {
    const player = this.state.player;
    const shift = player.shift;
    if (!shift) return;
    const job = getJob(shift.jobId);
    player.shift = null;
    if (!job) return;

    try {
      this.ledger.post({
        id: `payroll:${at}`,
        idempotencyKey: `payroll:${at}:${job.id}`,
        type: "payroll",
        memo: `Nómina: ${job.title}`,
        at,
        postings: [
          { accountId: TREASURY_ACCOUNT, amountMinor: -job.payMinor },
          { accountId: PLAYER_ACCOUNT, amountMinor: job.payMinor },
        ],
      });
      this.state.ledger = this.ledger.snapshot();
      this.state.flags.worked = true;
      this.state.stats.shifts += 1;
      this.pushLog(at, "money", `Cobraste ${formatCup(job.payMinor)} por tu turno de ${job.title}.`);
    } catch (error) {
      const message = error instanceof LedgerError ? error.message : "Error contable";
      this.pushLog(at, "info", `El turno no pudo pagarse: ${message}`);
    }
  }

  startSiesta(now: number): ActionResult {
    this.tick(now);
    const player = this.state.player;
    if (player.siesta) return { ok: false, message: "Ya estás descansando." };
    if (player.shift) return { ok: false, message: "No puedes dormir durante un turno." };
    if (!this.isNear("casa") && !this.isNear("parque")) {
      return { ok: false, message: "Descansa en tu vivienda o en el parque." };
    }
    if (player.energy >= 100) return { ok: false, message: "No necesitas descansar ahora." };

    player.siesta = { startedAt: now, endsAt: now + SIESTA_SECONDS * 1000 };
    this.pushLog(now, "rest", `Siesta de ${SIESTA_SECONDS} s. El reloj del mundo no se detiene.`);
    return { ok: true, message: `Siesta iniciada (${SIESTA_SECONDS} s).` };
  }

  private finishSiesta(at: number): void {
    const player = this.state.player;
    player.siesta = null;
    player.siestaUses += 1;
    const gain = player.siestaUses <= 3 ? 25 : 12;
    player.energy = clamp(player.energy + gain, 0, 100);
    player.mood = clamp(player.mood + 3, 0, 100);
    this.pushLog(at, "rest", `Siesta terminada: +${gain} de energía.`);
  }

  sleep(now: number): ActionResult {
    this.tick(now);
    const player = this.state.player;
    if (!this.isNear("casa")) {
      return { ok: false, message: "Solo puedes dormir en tu vivienda." };
    }
    if (player.sleepUses >= 3) {
      return { ok: false, message: "Ya usaste las tres recuperaciones completas de hoy." };
    }
    if (player.energy >= 100) {
      return { ok: false, message: "Ya tienes la energía completa." };
    }
    player.energy = 100;
    player.mood = clamp(player.mood + 8, 0, 100);
    player.sleepUses += 1;
    this.pushLog(now, "rest", "Dormiste y recuperaste toda la energía.");
    return { ok: true, message: "Energía recuperada al 100%." };
  }

  buyFood(now: number): ActionResult {
    this.tick(now);
    const player = this.state.player;
    if (!this.isNear("bodega") && !this.isNear("mercado")) {
      return { ok: false, message: "Compra comida en la bodega o en el mercado." };
    }
    try {
      this.ledger.post({
        id: `food:${now}`,
        idempotencyKey: `food:${now}:${this.ledger.listTransactions().length}`,
        type: "purchase",
        memo: "Compra de alimentos",
        at: now,
        postings: [
          { accountId: PLAYER_ACCOUNT, amountMinor: -FOOD_COST_MINOR },
          { accountId: MARKET_ACCOUNT, amountMinor: FOOD_COST_MINOR },
        ],
      });
      this.state.ledger = this.ledger.snapshot();
      player.energy = clamp(player.energy + 22, 0, 100);
      player.mood = clamp(player.mood + 6, 0, 100);
      this.pushLog(now, "money", `Compraste alimentos por ${formatCup(FOOD_COST_MINOR)}.`);
      return { ok: true, message: `Comiste por ${formatCup(FOOD_COST_MINOR)}.` };
    } catch (error) {
      const message = error instanceof LedgerError ? error.message : "Compra rechazada";
      return { ok: false, message };
    }
  }

  travel(toTerritoryId: string, now: number): ActionResult {
    this.tick(now);
    const player = this.state.player;
    if (!this.isNear("terminal")) {
      return { ok: false, message: "Debes estar en la terminal para viajar." };
    }
    if (player.travel) return { ok: false, message: "Ya estás de viaje." };
    if (player.shift) return { ok: false, message: "No puedes viajar durante un turno." };
    if (toTerritoryId === player.territoryId) {
      return { ok: false, message: "Ya estás en ese territorio." };
    }
    const from = getTerritory(player.territoryId);
    const to = getTerritory(toTerritoryId);
    const fare = fareTo(from, to);
    const duration = travelSeconds(from, to);

    try {
      this.ledger.post({
        id: `fare:${now}`,
        idempotencyKey: `fare:${now}:${to.id}`,
        type: "travel_fare",
        memo: `Pasaje ${from.capital} → ${to.capital}`,
        at: now,
        postings: [
          { accountId: PLAYER_ACCOUNT, amountMinor: -fare },
          { accountId: TRANSPORT_ACCOUNT, amountMinor: fare },
        ],
      });
      this.state.ledger = this.ledger.snapshot();
    } catch (error) {
      const message = error instanceof LedgerError ? error.message : "Viaje rechazado";
      return { ok: false, message };
    }

    player.travel = { toTerritoryId, startedAt: now, endsAt: now + duration * 1000 };
    this.pushLog(now, "travel", `Pagaste ${formatCup(fare)} por el pasaje a ${to.capital}.`);
    return {
      ok: true,
      message: `Viaje a ${to.capital} (${formatDuration(duration)}).`,
    };
  }

  private finishTravel(at: number): void {
    const player = this.state.player;
    const travel = player.travel;
    if (!travel) return;
    player.travel = null;
    const to = getTerritory(travel.toTerritoryId);
    const district = buildDistrict(to.id);
    this.districts.set(to.id, district);
    player.territoryId = to.id;
    player.position = { ...district.spawn };
    player.energy = clamp(player.energy - 8, 0, 100);
    this.state.flags.traveled = true;
    this.state.stats.trips += 1;
    this.pushLog(at, "travel", `Llegaste a ${to.capital}, ${to.name}.`);
  }

  // ------------------------------------------------------------------ estado

  /** Progreso del tutorial, de 0 a 4. */
  get tutorialStep(): number {
    const flags = this.state.flags;
    if (!flags.bankVisited) return 0;
    if (!flags.employed) return 1;
    if (!flags.worked) return 2;
    if (!flags.traveled) return 3;
    return 4;
  }

  reconcile(): { ok: boolean; errors: string[] } {
    return this.ledger.reconcile();
  }

  private pushLog(at: number, kind: LogEntry["kind"], text: string): void {
    this.state.log.push({ id: `log-${at}-${this.state.log.length}`, at, kind, text });
    if (this.state.log.length > 60) this.state.log.splice(0, this.state.log.length - 60);
  }
}

export function formatCup(minor: number): string {
  const sign = minor < 0 ? "-" : "";
  const absolute = Math.abs(minor);
  const integer = Math.floor(absolute / 100);
  const cents = (absolute % 100).toString().padStart(2, "0");
  const grouped = integer.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `${sign}${grouped},${cents} CUP`;
}

function workplaceLabel(job: Job): string {
  switch (job.workplace) {
    case "bodega":
      return "la bodega";
    case "mercado":
      return "el Mercado Estatal";
    case "banco":
      return "Némesis Bank";
    default:
      return "tu centro de trabajo";
  }
}

export function nearbyHint(building: Building | null): string {
  if (!building) return "Camina con WASD, flechas o toca el mapa.";
  switch (building.type) {
    case "banco":
      return "Némesis Bank — abre la app Banco del teléfono.";
    case "empleo":
      return "Órgano de Trabajo — solicita empleo con E.";
    case "bodega":
      return "Bodega — compra alimentos con E.";
    case "mercado":
      return "Mercado Estatal — compra alimentos con E.";
    case "terminal":
      return "Terminal — abre Viajes en el teléfono.";
    case "salud":
      return "Policlínico — servicio sanitario (próximamente).";
    case "casa":
      return "Vivienda estatal — duerme con E.";
    case "parque":
      return "Parque Central — descansa con E.";
  }
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

export function listTerritories() {
  return TERRITORIES;
}
