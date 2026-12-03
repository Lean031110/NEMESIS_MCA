/**
 * Catálogo mínimo de empleo del prototipo (docs/02 §2, docs/09 F3).
 * Los importes son valores de prueba, no cifras oficiales ni salarios reales.
 */

import type { LocationType } from "./geo";

export interface Job {
  id: string;
  title: string;
  employer: string;
  workplace: LocationType;
  payMinor: number;
  energyCost: number;
  /** Duración comprimida del turno, en segundos reales, solo para el prototipo. */
  durationSeconds: number;
  description: string;
}

export const JOBS: Job[] = [
  {
    id: "job-bodega-auxiliar",
    title: "Auxiliar de bodega",
    employer: "Red de Bodegas del Estado",
    workplace: "bodega",
    payMinor: 12_000,
    energyCost: 16,
    durationSeconds: 16,
    description: "Recibir mercancía, ordenar estantes y atender el mandado semanal.",
  },
  {
    id: "job-mercado-vendedor",
    title: "Vendedor de mercado",
    employer: "Mercado Estatal",
    workplace: "mercado",
    payMinor: 14_500,
    energyCost: 18,
    durationSeconds: 20,
    description: "Pesar, cobrar y registrar las ventas del turno.",
  },
  {
    id: "job-banco-cajero",
    title: "Auxiliar de caja",
    employer: "Némesis Bank",
    workplace: "banco",
    payMinor: 16_000,
    energyCost: 12,
    durationSeconds: 18,
    description: "Atender ventanilla y verificar recibos. Requiere credencial interna.",
  },
];

export function getJob(id: string): Job | undefined {
  return JOBS.find((job) => job.id === id);
}

export function jobsForTerritory(index: number): Job[] {
  // Oferta estable por territorio: se rota el orden según el índice del territorio.
  if (JOBS.length === 0) return [];
  const offset = index % JOBS.length;
  return [...JOBS.slice(offset), ...JOBS.slice(0, offset)];
}
