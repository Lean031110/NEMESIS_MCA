/** Exportación JSON reproducible de resultados. */

import type { SimulationResult } from '../engine/simulation.ts';

export interface JsonExportOptions {
  readonly includeSeries: boolean;
  readonly includeConfig: boolean;
}

export function toJson(result: SimulationResult, options: JsonExportOptions = { includeSeries: true, includeConfig: true }): string {
  const payload = {
    schema: 'nemesis-cuba/economy-lab/result@1',
    generatedAt: new Date(0).toISOString(),
    summary: result.summary,
    checks: {
      journalSize: result.journalSize,
      invariantFailures: result.invariantFailures,
      reconciles: result.summary.reconciles,
    },
    config: options.includeConfig ? result.config : undefined,
    series: options.includeSeries ? result.series : undefined,
  };
  return `${JSON.stringify(payload, null, 2)}\n`;
}

/** Huella estable para comparar dos ejecuciones (determinismo). */
export function resultFingerprint(result: SimulationResult): string {
  const last = result.series[result.series.length - 1];
  const first = result.series[0];
  return JSON.stringify({
    scenario: result.summary.scenarioId,
    seed: result.summary.seed,
    days: result.summary.days,
    households: result.summary.households,
    firstCpi: first?.cpi,
    lastCpi: last?.cpi,
    m1: last?.m1,
    treasury: last?.treasuryCash,
    issued: last?.issuedNet,
    journal: result.journalSize,
    failures: result.invariantFailures.length,
  });
}
