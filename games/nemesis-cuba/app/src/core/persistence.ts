/**
 * Persistencia local del prototipo. No sustituye al servidor autoritativo:
 * guarda el estado para poder continuar la sesión en el mismo navegador.
 */

import { GameWorld, type GameState } from "./sim";

const STORAGE_KEY = "nemesis-cuba.save.v1";

export function saveGame(world: GameWorld): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(world.snapshot));
  } catch {
    // Almacenamiento lleno o bloqueado: el juego sigue en memoria.
  }
}

export function loadGame(now: number): GameWorld | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as GameState;
    if (!parsed || parsed.version !== 1 || !parsed.player || !parsed.ledger) return null;
    if (!Array.isArray(parsed.ledger.transactions)) return null;
    const world = GameWorld.fromState(parsed);
    world.applyOfflineProgress(now);
    return world;
  } catch {
    return null;
  }
}

export function clearGame(): void {
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Sin almacenamiento disponible: nada que borrar.
  }
}

export function hasSave(): boolean {
  try {
    return localStorage.getItem(STORAGE_KEY) !== null;
  } catch {
    return false;
  }
}
