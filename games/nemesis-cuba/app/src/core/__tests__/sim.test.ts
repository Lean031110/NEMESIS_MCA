import { describe, expect, it } from "vitest";
import { GameWorld, SIESTA_SECONDS, START_GRANT_MINOR, formatCup } from "../sim";
import { fareTo, getTerritory } from "../geo";
import { getJob } from "../jobs";

const T0 = Date.UTC(2026, 11, 3, 14, 0, 0);

function worldAt(type: "empleo" | "bodega" | "terminal" | "casa" | "parque") {
  const world = GameWorld.create("prueba", "la-habana", T0);
  const building = world.district.buildings.find((entry) => entry.type === type);
  if (!building) throw new Error(`Sin edificio ${type}`);
  world.player.position = { x: building.door.x + 0.5, y: building.door.y + 0.5 };
  return world;
}

describe("núcleo de simulación", () => {
  it("crea un personaje con asignación inicial y libros cuadrados", () => {
    const world = GameWorld.create("prueba", "la-habana", T0);
    expect(world.balanceMinor).toBe(START_GRANT_MINOR);
    expect(world.territory.id).toBe("la-habana");
    expect(world.reconcile().ok).toBe(true);
    expect(world.player.energy).toBe(100);
  });

  it("paga un turno de trabajo mediante nómina contable", () => {
    const world = worldAt("empleo");
    const job = getJob("job-bodega-auxiliar")!;
    expect(world.applyForJob(job.id, T0).ok).toBe(true);

    const bodega = world.district.buildings.find((entry) => entry.type === "bodega")!;
    world.player.position = { x: bodega.door.x + 0.5, y: bodega.door.y + 0.5 };
    expect(world.startShift(T0 + 1_000).ok).toBe(true);

    world.tick(T0 + 1_000 + job.durationSeconds * 1000 + 1);
    expect(world.balanceMinor).toBe(START_GRANT_MINOR + job.payMinor);
    expect(world.reconcile().ok).toBe(true);
    expect(world.flags.worked).toBe(true);
  });

  it("cobra el pasaje y cambia de territorio al llegar", () => {
    const world = worldAt("terminal");
    const destination = getTerritory("santiago-de-cuba");
    const fare = fareTo(world.territory, destination);

    const result = world.travel(destination.id, T0);
    expect(result.ok).toBe(true);
    expect(world.balanceMinor).toBe(START_GRANT_MINOR - fare);
    expect(world.player.travel).not.toBeNull();

    world.tick(T0 + 60_000);
    expect(world.player.territoryId).toBe(destination.id);
    expect(world.player.travel).toBeNull();
    expect(world.flags.traveled).toBe(true);
  });

  it("la siesta recupera energía sin mover el reloj del mundo", () => {
    const world = worldAt("parque");
    world.player.energy = 40;
    expect(world.startSiesta(T0).ok).toBe(true);
    const endsAt = world.player.siesta!.endsAt;
    expect(endsAt - T0).toBe(SIESTA_SECONDS * 1000);

    world.tick(endsAt + 1);
    expect(world.player.energy).toBeGreaterThan(40);
    expect(world.player.siesta).toBeNull();
  });

  it("no permite viajar sin saldo suficiente", () => {
    const world = worldAt("terminal");
    const fare = fareTo(world.territory, getTerritory("santiago-de-cuba"));
    let now = T0;

    // Viajes alternos hasta que el saldo no alcance para el siguiente pasaje.
    for (let trip = 0; trip < 10 && world.balanceMinor >= fare; trip += 1) {
      const destination = world.player.territoryId === "la-habana" ? "santiago-de-cuba" : "la-habana";
      const result = world.travel(destination, now);
      expect(result.ok).toBe(true);
      now += 60_000;
      world.tick(now);
      const terminal = world.district.buildings.find((entry) => entry.type === "terminal")!;
      world.player.position = { x: terminal.door.x + 0.5, y: terminal.door.y + 0.5 };
    }

    const block = world.travel("la-habana", now + 1_000);
    expect(block.ok).toBe(false);
    expect(block.message).toMatch(/Saldo insuficiente/);
    expect(world.balanceMinor).toBeGreaterThanOrEqual(0);
    expect(world.reconcile().ok).toBe(true);
  });

  it("formatea CUP con enteros en centavos", () => {
    expect(formatCup(1_234_567)).toBe("12.345,67 CUP");
    expect(formatCup(500_00)).toBe("500,00 CUP");
  });
});
