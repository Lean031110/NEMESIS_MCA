import { useEffect, useMemo, useState } from "react";
import { WorldCanvas, buildSnapshot, type Snapshot } from "./ui/WorldCanvas";
import { Phone, type PhoneApp } from "./ui/Phone";
import { GameWorld, formatCup, type ActionResult } from "./core/sim";
import { TERRITORIES, getTerritory, type Building } from "./core/geo";
import { formatDuration, formatHavanaTime } from "./core/clock";
import { clearGame, loadGame, saveGame } from "./core/persistence";

const TUTORIAL = [
  "Abre Banco en el teléfono y consulta tu saldo.",
  "Consigue empleo en el Órgano de Trabajo.",
  "Trabaja un turno en tu centro de trabajo.",
  "Viaja a otra provincia desde la Terminal.",
  "Base completada. Explora, trabaja y administra tu CUP.",
];

export function App() {
  const [world, setWorld] = useState<GameWorld | null>(null);
  const [snap, setSnap] = useState<Snapshot | null>(null);
  const [booted, setBooted] = useState(false);
  const [phoneOpen, setPhoneOpen] = useState(false);
  const [app, setApp] = useState<PhoneApp>("inicio");
  const [toast, setToast] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [province, setProvince] = useState("la-habana");
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    const loaded = loadGame(Date.now());
    if (loaded) {
      setWorld(loaded);
      setSnap(buildSnapshot(loaded));
    }
    setBooted(true);
  }, []);

  useEffect(() => {
    if (!world) return;
    const timer = window.setInterval(() => saveGame(world), 8_000);
    const onHide = () => saveGame(world);
    window.addEventListener("beforeunload", onHide);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("beforeunload", onHide);
      saveGame(world);
    };
  }, [world]);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 4_500);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const run = (action: () => ActionResult) => {
    const result = action();
    setToast(result.message);
    if (world) saveGame(world);
    if (world) setSnap(buildSnapshot(world));
  };

  const handleApp = (next: PhoneApp) => {
    if (world && next === "banco") {
      world.markBankVisited();
      setSnap(buildSnapshot(world));
      saveGame(world);
    }
    setApp(next);
  };

  const handleContext = (building: Building) => {
    if (!world) return;
    switch (building.type) {
      case "banco":
        world.markBankVisited();
        setApp("banco");
        setPhoneOpen(true);
        break;
      case "empleo":
        setApp("trabajo");
        setPhoneOpen(true);
        break;
      case "terminal":
        setApp("viajar");
        setPhoneOpen(true);
        break;
      case "bodega":
      case "mercado":
        run(() => world.buyFood(Date.now()));
        break;
      case "casa":
        run(() => world.sleep(Date.now()));
        break;
      case "parque":
        run(() => world.startSiesta(Date.now()));
        break;
      case "salud":
        setToast("Policlínico: servicio sanitario previsto para una fase posterior.");
        break;
    }
    setSnap(buildSnapshot(world));
    saveGame(world);
  };

  const startGame = () => {
    const clean = name.trim();
    if (!/^[a-zA-Z0-9_]{3,18}$/.test(clean)) {
      setFormError("Usa entre 3 y 18 caracteres: letras, números o guion bajo.");
      return;
    }
    const created = GameWorld.create(clean, province, Date.now());
    saveGame(created);
    setWorld(created);
    setSnap(buildSnapshot(created));
    setFormError(null);
    setApp("inicio");
    setPhoneOpen(true);
    setToast("Personaje creado. Consulta el tutorial en Inicio.");
  };

  const resetGame = () => {
    if (!window.confirm("¿Borrar la partida local y empezar de nuevo?")) return;
    clearGame();
    setWorld(null);
    setSnap(null);
    setPhoneOpen(false);
    setName("");
  };

  const objective = useMemo(() => {
    if (!snap) return TUTORIAL[0];
    return TUTORIAL[Math.min(snap.tutorialStep, TUTORIAL.length - 1)];
  }, [snap]);

  if (!booted) {
    return <div className="boot">Cargando NÉMESIS CUBA…</div>;
  }

  if (!world || !snap) {
    return (
      <div className="landing">
        <div className="landing-card">
          <img src="/logo.svg" alt="NÉMESIS CUBA" className="landing-logo" />
          <p className="landing-lead">
            Simulador de vida persistente inspirado en Cuba. Esta es la base jugable: un distrito
            2D, los 16 territorios conectados por viajes, empleo, energía y un banco con libro de
            doble partida.
          </p>
          <div className="notice">
            Prototipo local: sin servidor, sin multijugador y sin pagos. El CUP es dinero ficticio.
          </div>

          <label className="field">
            <span>Nombre visible</span>
            <input
              value={name}
              maxLength={18}
              onChange={(event) => setName(event.target.value)}
              placeholder="Ej.: yeni_habana"
              autoComplete="off"
            />
          </label>

          <label className="field">
            <span>Provincia de origen</span>
            <select value={province} onChange={(event) => setProvince(event.target.value)}>
              {TERRITORIES.map((territory) => (
                <option key={territory.id} value={territory.id}>
                  {territory.name}
                </option>
              ))}
            </select>
          </label>

          {formError && <p className="form-error">{formError}</p>}

          <button className="primary-button wide" onClick={startGame}>
            Entrar al mundo
          </button>
          <p className="fineprint center">
            Empiezas con 800,00 CUP ficticios y una habitación estatal en tu provincia de origen.
          </p>
        </div>
      </div>
    );
  }

  const shiftRemaining = snap.shiftEndsAt ? (snap.shiftEndsAt - snap.now) / 1000 : 0;
  const siestaRemaining = snap.siestaEndsAt ? (snap.siestaEndsAt - snap.now) / 1000 : 0;
  const travelRemaining = snap.travelEndsAt ? (snap.travelEndsAt - snap.now) / 1000 : 0;
  const shiftTotal = snap.shiftStartedAt && snap.shiftEndsAt ? (snap.shiftEndsAt - snap.shiftStartedAt) / 1000 : 1;
  const siestaTotal = snap.siestaStartedAt && snap.siestaEndsAt ? (snap.siestaEndsAt - snap.siestaStartedAt) / 1000 : 30;
  const travelTotal =
    snap.travelStartedAt && snap.travelEndsAt
      ? (snap.travelEndsAt - snap.travelStartedAt) / 1000
      : 1;

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <img src="/icon.svg" alt="" className="brand-mark" />
          <div>
            <strong>NÉMESIS CUBA</strong>
            <span>base jugable · F2</span>
          </div>
        </div>
        <div className="topbar-right">
          <span className="chip">Prototipo local</span>
          <span className="clock">{formatHavanaTime(snap.now)}</span>
        </div>
      </header>

      <main className="stage">
        <WorldCanvas
          world={world}
          paused={phoneOpen && window.innerWidth < 900}
          onStats={setSnap}
          onContext={handleContext}
        />

        <div className="hud hud-top">
          <div className="hud-location">
            <strong>{snap.capital}</strong>
            <span>{snap.territoryName}</span>
          </div>
          <div className="hud-money">
            <span>CUP disponible</span>
            <strong>{formatCup(snap.balanceMinor)}</strong>
          </div>
        </div>

        <div className="hud hud-bars">
          <Meter label="Energía" value={snap.energy} tone="energy" />
          <Meter label="Ánimo" value={snap.mood} tone="mood" />
        </div>

        {(shiftRemaining > 0 || siestaRemaining > 0 || travelRemaining > 0) && (
          <div className="hud hud-progress">
            {shiftRemaining > 0 && (
              <div className="progress-card">
                <span>Turno de {snap.shiftJobTitle}</span>
                <div className="progress">
                  <div
                    className="progress-fill"
                    style={{
                      width: `${Math.max(0, Math.min(100, 100 - (shiftRemaining / shiftTotal) * 100))}%`,
                    }}
                  />
                </div>
                <small>{formatDuration(shiftRemaining)}</small>
              </div>
            )}
            {siestaRemaining > 0 && (
              <div className="progress-card">
                <span>Siesta</span>
                <div className="progress">
                  <div
                    className="progress-fill"
                    style={{
                      width: `${Math.max(0, Math.min(100, 100 - (siestaRemaining / siestaTotal) * 100))}%`,
                    }}
                  />
                </div>
                <small>{formatDuration(siestaRemaining)}</small>
              </div>
            )}
            {travelRemaining > 0 && (
              <div className="progress-card">
                <span>En ruta a {snap.travelTo ? getTerritory(snap.travelTo).capital : "destino"}</span>
                <div className="progress">
                  <div
                    className="progress-fill"
                    style={{
                      width: `${Math.max(0, Math.min(100, 100 - (travelRemaining / travelTotal) * 100))}%`,
                    }}
                  />
                </div>
                <small>{formatDuration(travelRemaining)}</small>
              </div>
            )}
          </div>
        )}

        <div className="hud hud-bottom">
          <div className="objective">
            <span className="objective-label">Objetivo</span>
            <p>{objective}</p>
            {snap.nearby && (
              <button
                className="context-button"
                onClick={() => {
                  const building = world.nearestBuilding();
                  if (building) handleContext(building);
                }}
              >
                {actionLabel(snap)}
              </button>
            )}
            <small className="controls">WASD / flechas · toca el mapa · E para interactuar</small>
          </div>
        </div>
      </main>

      <button className="phone-toggle" onClick={() => setPhoneOpen((open) => !open)}>
        {phoneOpen ? "Cerrar teléfono" : "Teléfono"}
      </button>

      <div className={phoneOpen ? "phone-wrap open" : "phone-wrap"}>
        <Phone
          world={world}
          snap={snap}
          app={app}
          onApp={handleApp}
          onRun={run}
          onClose={() => setPhoneOpen(false)}
          onReset={resetGame}
        />
      </div>

      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}

function actionLabel(snap: Snapshot): string {
  switch (snap.nearby?.type) {
    case "banco":
      return "Abrir Némesis Bank";
    case "empleo":
      return "Ver vacantes";
    case "terminal":
      return "Abrir viajes";
    case "bodega":
    case "mercado":
      return "Comprar alimentos (80,00 CUP)";
    case "casa":
      return "Dormir";
    case "parque":
      return "Siesta de 30 s";
    default:
      return "Interactuar";
  }
}

function Meter({ label, value, tone }: { label: string; value: number; tone: string }) {
  return (
    <div className="meter">
      <span>{label}</span>
      <div className="meter-track">
        <div className={`meter-fill ${tone}`} style={{ width: `${Math.round(value)}%` }} />
      </div>
      <small>{Math.round(value)}</small>
    </div>
  );
}
