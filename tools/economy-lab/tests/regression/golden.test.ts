import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createSimulation } from '../../src/engine/simulation.ts';
import { hashSeed } from '../../src/core/rng.ts';

const GOLDEN = {
  seed: 20261203,
  days: 20,
  households: 200,
  seriesHash: 'a43493ce',
  m1End: 408033944,
  cpiEnd: 14055.518207282916,
};

test('regresión: una configuración fija produce exactamente la misma serie', () => {
  const result = createSimulation({
    seed: GOLDEN.seed,
    days: GOLDEN.days,
    household: { households: GOLDEN.households },
    scenarioId: 'golden',
  }).run();
  const payload = result.series
    .map((snapshot) => `${snapshot.day}:${snapshot.cpi}:${snapshot.m1}:${snapshot.treasuryCash}:${snapshot.foodPrice}:${snapshot.unemploymentBp}`)
    .join('|');
  const hash = hashSeed(payload).toString(16);
  const last = result.series[result.series.length - 1];
  assert.equal(hash, GOLDEN.seriesHash, `hash=${hash} m1=${last?.m1} cpi=${last?.cpi}`);
  assert.equal(last?.m1, GOLDEN.m1End);
  assert.equal(last?.cpi, GOLDEN.cpiEnd);
  assert.equal(result.summary.reconciles, true);
});
