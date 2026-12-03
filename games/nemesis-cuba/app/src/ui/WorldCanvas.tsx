import { useEffect, useRef } from "react";
import {
  MAP_H,
  MAP_W,
  TILE,
  type Building,
  type LocationType,
  type TileKind,
} from "../core/geo";
import type { GameWorld } from "../core/sim";
import { nearbyHint } from "../core/sim";
import { havanaParts } from "../core/clock";

export interface Snapshot {
  now: number;
  energy: number;
  mood: number;
  health: number;
  balanceMinor: number;
  territoryId: string;
  territoryName: string;
  capital: string;
  nearby: { type: LocationType; name: string } | null;
  hint: string;
  tutorialStep: number;
  jobTitle: string | null;
  shiftEndsAt: number | null;
  shiftStartedAt: number | null;
  shiftJobTitle: string | null;
  siestaEndsAt: number | null;
  siestaStartedAt: number | null;
  travelEndsAt: number | null;
  travelStartedAt: number | null;
  travelTo: string | null;
  sleepUses: number;
  siestaUses: number;
  shifts: number;
  trips: number;
  atWorkplace: boolean;
  atTerminal: boolean;
  atEmployment: boolean;
  atRest: boolean;
  atFood: boolean;
}

interface Props {
  world: GameWorld;
  paused: boolean;
  onStats: (snapshot: Snapshot) => void;
  onContext: (building: Building) => void;
}

const ROOF: Record<LocationType, string> = {
  banco: "#2f6f7a",
  empleo: "#8a5a3b",
  bodega: "#a8563f",
  mercado: "#b5853f",
  terminal: "#4a5a7a",
  salud: "#6f8f6a",
  parque: "#4f7f3f",
  casa: "#c08a6a",
};

const SIGN: Record<LocationType, string> = {
  banco: "BANCO",
  empleo: "EMPLEO",
  bodega: "BODEGA",
  mercado: "MERCADO",
  terminal: "TERMINAL",
  salud: "SALUD",
  parque: "PARQUE",
  casa: "VIVIENDA",
};

function colorForTile(kind: TileKind, x: number, y: number): string {
  const noise = ((x * 73856093) ^ (y * 19349663)) % 7;
  switch (kind) {
    case "grass":
      return noise === 0 ? "#668c43" : "#6f9448";
    case "walk":
      return noise === 0 ? "#b9a98c" : "#c2b394";
    case "road":
      return "#3f4650";
    case "plaza":
      return noise === 0 ? "#bf9c60" : "#c9a86a";
    case "park":
      return noise === 0 ? "#4a7a3a" : "#527f41";
    default:
      return "#6f9448";
  }
}

export function WorldCanvas({ world, paused, onStats, onContext }: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const pausedRef = useRef(paused);
  const contextRef = useRef(onContext);
  const statsRef = useRef(onStats);
  const worldRef = useRef(world);

  pausedRef.current = paused;
  contextRef.current = onContext;
  statsRef.current = onStats;
  worldRef.current = world;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const keys = new Set<string>();
    let target: { x: number; y: number } | null = null;
    let raf = 0;
    let last = performance.now();
    let lastStats = 0;
    let cameraX = world.player.position.x;
    let cameraY = world.player.position.y;
    let facing = 1;
    let walkPhase = 0;

    const resize = () => {
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.imageSmoothingEnabled = false;
    };
    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(canvas);

    const onKeyDown = (event: KeyboardEvent) => {
      const key = event.key.toLowerCase();
      if (["w", "a", "s", "d", "arrowup", "arrowdown", "arrowleft", "arrowright"].includes(key)) {
        keys.add(key);
        target = null;
        event.preventDefault();
      }
      if (key === "e" && !pausedRef.current) {
        const building = worldRef.current.nearestBuilding();
        if (building) contextRef.current(building);
      }
    };
    const onKeyUp = (event: KeyboardEvent) => keys.delete(event.key.toLowerCase());
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);

    const onPointer = (event: PointerEvent) => {
      if (pausedRef.current) return;
      const rect = canvas.getBoundingClientRect();
      const scale = 1.55;
      const screenX = event.clientX - rect.left;
      const screenY = event.clientY - rect.top;
      const worldX = cameraX + (screenX - rect.width / 2) / (TILE * scale);
      const worldY = cameraY + (screenY - rect.height / 2) / (TILE * scale);
      target = { x: worldX, y: worldY };
    };
    canvas.addEventListener("pointerdown", onPointer);

    const frame = (nowMs: number) => {
      const dt = Math.min(0.1, (nowMs - last) / 1000);
      last = nowMs;
      const activeWorld = worldRef.current;
      if (!pausedRef.current) {
        activeWorld.tick(Date.now());

        let dx = 0;
        let dy = 0;
        if (keys.has("a") || keys.has("arrowleft")) dx -= 1;
        if (keys.has("d") || keys.has("arrowright")) dx += 1;
        if (keys.has("w") || keys.has("arrowup")) dy -= 1;
        if (keys.has("s") || keys.has("arrowdown")) dy += 1;

        if (dx === 0 && dy === 0 && target) {
          const tdx = target.x - activeWorld.player.position.x;
          const tdy = target.y - activeWorld.player.position.y;
          const distance = Math.hypot(tdx, tdy);
          if (distance < 0.25) target = null;
          else {
            dx = tdx / distance;
            dy = tdy / distance;
          }
        }

        if (dx !== 0 || dy !== 0) {
          activeWorld.move(dx, dy, dt);
          if (dx !== 0) facing = dx > 0 ? 1 : -1;
          walkPhase += dt * 9;
        }
      }

      // Cámara suave.
      const cameraTargetX = activeWorld.player.position.x;
      const cameraTargetY = activeWorld.player.position.y;
      cameraX += (cameraTargetX - cameraX) * Math.min(1, dt * 8);
      cameraY += (cameraTargetY - cameraY) * Math.min(1, dt * 8);

      draw(ctx, canvas, activeWorld, cameraX, cameraY, facing, walkPhase);

      if (nowMs - lastStats > 120) {
        lastStats = nowMs;
        statsRef.current(buildSnapshot(activeWorld));
      }
      raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);

    return () => {
      cancelAnimationFrame(raf);
      observer.disconnect();
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      canvas.removeEventListener("pointerdown", onPointer);
    };
  }, []);

  return <canvas ref={canvasRef} className="world-canvas" aria-label="Mapa del distrito" />;
}

export function buildSnapshot(world: GameWorld): Snapshot {
  const nearest = world.nearestBuilding();
  const job = world.job;
  const workplace = job ? world.isNear(job.workplace) !== null : false;
  return {
    now: Date.now(),
    energy: world.player.energy,
    mood: world.player.mood,
    health: world.player.health,
    balanceMinor: world.balanceMinor,
    territoryId: world.player.territoryId,
    territoryName: world.territory.name,
    capital: world.territory.capital,
    nearby: nearest ? { type: nearest.type, name: nearest.name } : null,
    hint: nearbyHint(nearest),
    tutorialStep: world.tutorialStep,
    jobTitle: job ? job.title : null,
    shiftEndsAt: world.player.shift?.endsAt ?? null,
    shiftStartedAt: world.player.shift?.startedAt ?? null,
    shiftJobTitle: world.player.shift ? job?.title ?? null : null,
    siestaEndsAt: world.player.siesta?.endsAt ?? null,
    siestaStartedAt: world.player.siesta?.startedAt ?? null,
    travelEndsAt: world.player.travel?.endsAt ?? null,
    travelStartedAt: world.player.travel?.startedAt ?? null,
    travelTo: world.player.travel?.toTerritoryId ?? null,
    sleepUses: world.player.sleepUses,
    siestaUses: world.player.siestaUses,
    shifts: world.stats.shifts,
    trips: world.stats.trips,
    atWorkplace: workplace,
    atTerminal: world.isNear("terminal") !== null,
    atEmployment: world.isNear("empleo") !== null,
    atRest: world.isNear("casa") !== null || world.isNear("parque") !== null,
    atFood: world.isNear("bodega") !== null || world.isNear("mercado") !== null,
  };
}

function draw(
  ctx: CanvasRenderingContext2D,
  canvas: HTMLCanvasElement,
  world: GameWorld,
  cameraX: number,
  cameraY: number,
  facing: number,
  walkPhase: number,
) {
  const rect = canvas.getBoundingClientRect();
  const width = rect.width;
  const height = rect.height;
  const scale = 1.55;
  const viewW = width / (TILE * scale);
  const viewH = height / (TILE * scale);

  const camX = Math.min(Math.max(cameraX, viewW / 2), MAP_W - viewW / 2);
  const camY = Math.min(Math.max(cameraY, viewH / 2), MAP_H - viewH / 2);

  const originX = width / 2 - camX * TILE * scale;
  const originY = height / 2 - camY * TILE * scale;

  ctx.fillStyle = "#243b2c";
  ctx.fillRect(0, 0, width, height);

  const district = world.district;
  const minX = Math.max(0, Math.floor(camX - viewW / 2) - 1);
  const maxX = Math.min(MAP_W - 1, Math.ceil(camX + viewW / 2) + 1);
  const minY = Math.max(0, Math.floor(camY - viewH / 2) - 1);
  const maxY = Math.min(MAP_H - 1, Math.ceil(camY + viewH / 2) + 1);

  for (let y = minY; y <= maxY; y += 1) {
    for (let x = minX; x <= maxX; x += 1) {
      const kind = district.tiles[y][x];
      ctx.fillStyle = colorForTile(kind, x, y);
      ctx.fillRect(
        originX + x * TILE * scale,
        originY + y * TILE * scale,
        TILE * scale + 1,
        TILE * scale + 1,
      );
      if (kind === "road") {
        ctx.fillStyle = "rgba(222, 196, 122, 0.55)";
        ctx.fillRect(
          originX + x * TILE * scale + TILE * scale * 0.1,
          originY + y * TILE * scale + TILE * scale * 0.47,
          TILE * scale * 0.35,
          TILE * scale * 0.06,
        );
      }
      if (kind === "plaza") {
        ctx.strokeStyle = "rgba(90, 66, 34, 0.25)";
        ctx.lineWidth = 1;
        ctx.strokeRect(
          originX + x * TILE * scale,
          originY + y * TILE * scale,
          TILE * scale,
          TILE * scale,
        );
      }
      if (kind === "park" && (x * 7 + y * 3) % 5 === 0) {
        ctx.fillStyle = "#2f5a2a";
        ctx.beginPath();
        ctx.arc(
          originX + (x + 0.5) * TILE * scale,
          originY + (y + 0.4) * TILE * scale,
          TILE * scale * 0.32,
          0,
          Math.PI * 2,
        );
        ctx.fill();
      }
    }
  }

  // Edificios (ordenados por Y para profundidad).
  const visible = district.buildings
    .filter((b) => b.x <= maxX + 2 && b.x + b.w >= minX - 2 && b.y <= maxY + 2 && b.y + b.h >= minY - 2)
    .sort((a, b) => a.door.y - b.door.y);

  for (const building of visible) {
    drawBuilding(ctx, building, originX, originY, scale);
  }

  // Personaje.
  const px = originX + world.player.position.x * TILE * scale;
  const py = originY + world.player.position.y * TILE * scale;
  const u = TILE * scale;
  ctx.fillStyle = "rgba(0,0,0,0.28)";
  ctx.beginPath();
  ctx.ellipse(px, py + u * 0.08, u * 0.26, u * 0.12, 0, 0, Math.PI * 2);
  ctx.fill();

  const bob = Math.sin(walkPhase) * u * 0.03;
  ctx.fillStyle = "#3d2b22";
  ctx.fillRect(px - u * 0.11, py - u * 0.62 + bob, u * 0.22, u * 0.2); // pelo
  ctx.fillStyle = "#b9825c";
  ctx.fillRect(px - u * 0.1, py - u * 0.56 + bob, u * 0.2, u * 0.22); // cara
  ctx.fillStyle = "#c8563f";
  ctx.fillRect(px - u * 0.15, py - u * 0.34 + bob, u * 0.3, u * 0.24); // camisa
  ctx.fillStyle = "#2f4a63";
  ctx.fillRect(px - u * 0.13, py - u * 0.12 + bob, u * 0.26, u * 0.16); // pantalón
  ctx.fillStyle = "#f4e6c8";
  ctx.fillRect(px + facing * u * 0.02, py - u * 0.44 + bob, u * 0.03, u * 0.03); // ojos

  // Tarde/noche.
  const hour = Number(havanaParts(Date.now()).hour);
  const nightStrength = hour >= 19 || hour < 6.5 ? 0.42 : hour >= 17.5 ? 0.18 : 0;
  if (nightStrength > 0) {
    ctx.fillStyle = `rgba(10, 22, 48, ${nightStrength})`;
    ctx.fillRect(0, 0, width, height);
    for (const building of visible) {
      if (building.type === "parque") continue;
      ctx.fillStyle = "rgba(255, 205, 120, 0.85)";
      const wx = originX + (building.x + building.w / 2) * TILE * scale;
      const wy = originY + (building.y + building.h * 0.4) * TILE * scale;
      ctx.fillRect(wx - u * 0.08, wy, u * 0.16, u * 0.16);
    }
  }

  // Viñeta suave.
  const gradient = ctx.createRadialGradient(width / 2, height / 2, height * 0.3, width / 2, height / 2, height * 0.9);
  gradient.addColorStop(0, "rgba(0,0,0,0)");
  gradient.addColorStop(1, "rgba(0,0,0,0.28)");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, width, height);
}

function drawBuilding(
  ctx: CanvasRenderingContext2D,
  building: Building,
  originX: number,
  originY: number,
  scale: number,
) {
  const u = TILE * scale;
  const x = originX + building.x * u;
  const y = originY + building.y * u;
  const w = building.w * u;
  const h = building.h * u;

  if (building.type === "parque") {
    ctx.strokeStyle = "rgba(24, 52, 32, 0.4)";
    ctx.lineWidth = 2;
    ctx.strokeRect(x + 4, y + 4, w - 8, h - 8);
    return;
  }

  ctx.fillStyle = "rgba(0,0,0,0.22)";
  ctx.fillRect(x + u * 0.08, y + u * 0.12, w, h);

  ctx.fillStyle = "#f0e2c6";
  ctx.fillRect(x, y + h * 0.28, w, h * 0.72);

  ctx.fillStyle = ROOF[building.type];
  ctx.fillRect(x, y, w, h * 0.34);
  ctx.fillStyle = "rgba(0,0,0,0.18)";
  for (let i = 1; i < 5; i += 1) {
    ctx.fillRect(x, y + (h * 0.34 * i) / 5, w, 1.5);
  }

  // Puerta.
  ctx.fillStyle = "#3a2a20";
  ctx.fillRect(x + w * 0.42, y + h * 0.6, w * 0.16, h * 0.4);
  ctx.fillStyle = "#8a6a3a";
  ctx.fillRect(x + w * 0.44, y + h * 0.64, w * 0.12, h * 0.1);

  // Ventanas.
  ctx.fillStyle = "#3e6b72";
  ctx.fillRect(x + w * 0.12, y + h * 0.46, w * 0.16, h * 0.16);
  ctx.fillRect(x + w * 0.72, y + h * 0.46, w * 0.16, h * 0.16);

  // Letrero.
  const label = SIGN[building.type];
  ctx.font = `${Math.max(8, Math.round(u * 0.19))}px "Courier New", monospace`;
  ctx.textAlign = "center";
  ctx.fillStyle = "rgba(10, 26, 30, 0.75)";
  const textWidth = ctx.measureText(label).width;
  ctx.fillRect(x + w / 2 - textWidth / 2 - 3, y + h * 0.36, textWidth + 6, u * 0.24);
  ctx.fillStyle = "#f4e6c8";
  ctx.fillText(label, x + w / 2, y + h * 0.36 + u * 0.18);
}
