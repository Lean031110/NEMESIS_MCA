/**
 * Geografía del prototipo: los 15 territorios provinciales y el municipio
 * especial, más un distrito jugable generado de forma determinista por territorio.
 *
 * Las coordenadas del mapa nacional son esquemáticas, para el mapa de viajes del
 * juego: no son límites geográficos reales ni una fuente oficial. El inventario
 * municipal definitivo sigue pendiente en docs/05 y docs/42 (F0-024).
 */

export const TILE = 32;
export const MAP_W = 44;
export const MAP_H = 30;

export type LocationType =
  | "bodega"
  | "banco"
  | "empleo"
  | "mercado"
  | "terminal"
  | "salud"
  | "parque"
  | "casa";

export interface Territory {
  id: string;
  name: string;
  capital: string;
  region: "occidente" | "centro" | "oriente" | "especial";
  /** Posición esquemática 0..1 en el mapa nacional del juego. */
  map: { x: number; y: number };
  accent: string;
}

export const TERRITORIES: Territory[] = [
  { id: "pinar-del-rio", name: "Pinar del Río", capital: "Pinar del Río", region: "occidente", map: { x: 0.1, y: 0.16 }, accent: "#4e8f5a" },
  { id: "artemisa", name: "Artemisa", capital: "Artemisa", region: "occidente", map: { x: 0.2, y: 0.27 }, accent: "#6a9a4f" },
  { id: "la-habana", name: "La Habana", capital: "La Habana", region: "occidente", map: { x: 0.27, y: 0.34 }, accent: "#c8563f" },
  { id: "mayabeque", name: "Mayabeque", capital: "San José de las Lajas", region: "occidente", map: { x: 0.37, y: 0.35 }, accent: "#7f9c46" },
  { id: "matanzas", name: "Matanzas", capital: "Matanzas", region: "occidente", map: { x: 0.48, y: 0.36 }, accent: "#3c8f95" },
  { id: "villa-clara", name: "Villa Clara", capital: "Santa Clara", region: "centro", map: { x: 0.58, y: 0.43 }, accent: "#b3853f" },
  { id: "cienfuegos", name: "Cienfuegos", capital: "Cienfuegos", region: "centro", map: { x: 0.52, y: 0.51 }, accent: "#3a7e9c" },
  { id: "sancti-spiritus", name: "Sancti Spíritus", capital: "Sancti Spíritus", region: "centro", map: { x: 0.63, y: 0.5 }, accent: "#9a6b45" },
  { id: "ciego-de-avila", name: "Ciego de Ávila", capital: "Ciego de Ávila", region: "centro", map: { x: 0.7, y: 0.45 }, accent: "#8a8f3c" },
  { id: "camaguey", name: "Camagüey", capital: "Camagüey", region: "centro", map: { x: 0.78, y: 0.47 }, accent: "#b0693f" },
  { id: "las-tunas", name: "Las Tunas", capital: "Las Tunas", region: "oriente", map: { x: 0.85, y: 0.53 }, accent: "#7d8f4a" },
  { id: "holguin", name: "Holguín", capital: "Holguín", region: "oriente", map: { x: 0.91, y: 0.49 }, accent: "#4f8a6b" },
  { id: "granma", name: "Granma", capital: "Bayamo", region: "oriente", map: { x: 0.86, y: 0.61 }, accent: "#5f8f43" },
  { id: "santiago-de-cuba", name: "Santiago de Cuba", capital: "Santiago de Cuba", region: "oriente", map: { x: 0.93, y: 0.66 }, accent: "#a94f3f" },
  { id: "guantanamo", name: "Guantánamo", capital: "Guantánamo", region: "oriente", map: { x: 0.94, y: 0.57 }, accent: "#8f7a3c" },
  { id: "isla-de-la-juventud", name: "Municipio especial Isla de la Juventud", capital: "Nueva Gerona", region: "especial", map: { x: 0.3, y: 0.56 }, accent: "#2f7f8a" },
];

export function getTerritory(id: string): Territory {
  const territory = TERRITORIES.find((entry) => entry.id === id);
  if (!territory) throw new Error(`Territorio desconocido: ${id}`);
  return territory;
}

export function territoryDistance(a: Territory, b: Territory): number {
  const dx = a.map.x - b.map.x;
  const dy = a.map.y - b.map.y;
  return Math.sqrt(dx * dx + dy * dy);
}

/** Tarifa ficticia del prototipo, en centavos de CUP. No representa una tarifa real. */
export function fareTo(from: Territory, to: Territory): number {
  const distance = territoryDistance(from, to);
  return Math.max(5_000, Math.round((25 + distance * 260) / 25) * 25 * 100);
}

/** Duración ficticia del prototipo en segundos (NC-053 fija el máximo objetivo de 3 min). */
export function travelSeconds(from: Territory, to: Territory): number {
  const distance = territoryDistance(from, to);
  return Math.min(45, Math.round(8 + distance * 45));
}

export type TileKind = "grass" | "road" | "walk" | "plaza" | "park" | "floor";

export interface Building {
  id: string;
  type: LocationType;
  name: string;
  x: number;
  y: number;
  w: number;
  h: number;
  door: { x: number; y: number };
}

export interface District {
  territoryId: string;
  tiles: TileKind[][];
  solid: boolean[][];
  buildings: Building[];
  spawn: { x: number; y: number };
}

// PRNG determinista (mulberry32) para que el distrito sea reproducible.
function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const ROAD_ROWS = [6, 7, 15, 16, 24, 25];
const ROAD_COLS = [5, 6, 16, 17, 28, 29, 39, 40];

const HOUSING_NAMES = [
  "Habitación 1 — Edificio 12",
  "Habitación 4 — Edificio 7",
  "Apartamento 2B — Edificio 21",
  "Habitación 2 — Edificio 3",
  "Apartamento 1A — Edificio 9",
];

const requiredTypes: LocationType[] = [
  "banco",
  "empleo",
  "bodega",
  "mercado",
  "terminal",
  "salud",
  "parque",
  "casa",
];

export function buildDistrict(territoryId: string): District {
  const territory = getTerritory(territoryId);
  const rand = mulberry32(
    [...territoryId].reduce((acc, char) => acc + char.charCodeAt(0), 7),
  );

  const tiles: TileKind[][] = [];
  const solid: boolean[][] = [];
  for (let y = 0; y < MAP_H; y += 1) {
    const row: TileKind[] = [];
    const solidRow: boolean[] = [];
    for (let x = 0; x < MAP_W; x += 1) {
      row.push(rand() > 0.82 ? "grass" : "grass");
      solidRow.push(false);
    }
    tiles.push(row);
    solid.push(solidRow);
  }

  for (const y of ROAD_ROWS) {
    for (let x = 0; x < MAP_W; x += 1) tiles[y][x] = "road";
  }
  for (const x of ROAD_COLS) {
    for (let y = 0; y < MAP_H; y += 1) tiles[y][x] = "road";
  }
  // Aceras junto a las calles.
  for (let y = 0; y < MAP_H; y += 1) {
    for (let x = 0; x < MAP_W; x += 1) {
      if (tiles[y][x] !== "grass") continue;
      const nearRoad =
        (y > 0 && tiles[y - 1][x] === "road") ||
        (y < MAP_H - 1 && tiles[y + 1][x] === "road") ||
        (x > 0 && tiles[y][x - 1] === "road") ||
        (x < MAP_W - 1 && tiles[y][x + 1] === "road");
      if (nearRoad) tiles[y][x] = "walk";
    }
  }

  // Plaza central.
  for (let y = 18; y <= 23; y += 1) {
    for (let x = 18; x <= 27; x += 1) tiles[y][x] = "plaza";
  }

  const blocksX: Array<[number, number]> = [
    [1, 4],
    [7, 15],
    [18, 27],
    [30, 38],
    [41, 43],
  ];
  const blocksY: Array<[number, number]> = [
    [1, 5],
    [8, 14],
    [18, 23],
    [26, 29],
  ];

  const buildings: Building[] = [];
  let typeIndex = 0;

  const namesByType = (type: LocationType, index: number): string => {
    switch (type) {
      case "banco":
        return `Némesis Bank — Sucursal ${territory.capital}`;
      case "empleo":
        return `Órgano de Trabajo — ${territory.capital}`;
      case "bodega":
        return `Bodega "La Esperanza"`;
      case "mercado":
        return `Mercado Estatal ${territory.capital}`;
      case "terminal":
        return `Terminal de Ómnibus ${territory.capital}`;
      case "salud":
        return `Policlínico ${territory.capital}`;
      case "parque":
        return "Parque Central";
      case "casa":
        return HOUSING_NAMES[index % HOUSING_NAMES.length];
    }
  };

  const addBuilding = (x: number, y: number, w: number, h: number, type: LocationType) => {
    const index = buildings.length;
    buildings.push({
      id: `${territoryId}-loc-${index}`,
      type,
      name: namesByType(type, buildings.filter((b) => b.type === "casa").length),
      x,
      y,
      w,
      h,
      door: { x: x + Math.floor(w / 2), y: y + h - 1 },
    });
    if (type === "parque") {
      for (let ty = y; ty < y + h; ty += 1) {
        for (let tx = x; tx < x + w; tx += 1) tiles[ty][tx] = "park";
      }
      return;
    }
    for (let ty = y; ty < y + h; ty += 1) {
      for (let tx = x; tx < x + w; tx += 1) {
        solid[ty][tx] = true;
      }
    }
  };

  for (const [y0, y1] of blocksY) {
    for (const [x0, x1] of blocksX) {
      if (x0 === 18 && y0 === 18) continue; // plaza
      const width = x1 - x0 + 1;
      if (width < 3) continue;

      const type = typeIndex < requiredTypes.length ? requiredTypes[typeIndex] : "casa";
      typeIndex += 1;
      const w = Math.min(3, width);
      addBuilding(x0, y0, w, Math.min(2, y1 - y0 + 1), type);

      if (width >= 8 && typeIndex < 16) {
        const extraType: LocationType = typeIndex < requiredTypes.length ? requiredTypes[typeIndex] : "casa";
        typeIndex += 1;
        addBuilding(x1 - 2, y0 + 2, 3, 2, extraType);
      }
    }
  }

  return {
    territoryId,
    tiles,
    solid,
    buildings,
    spawn: { x: 22.5, y: 21 },
  };
}

export function locationForBuilding(building: Building): LocationType {
  return building.type;
}
