import type { GameWorld } from "../core/sim";
import { formatCup, type ActionResult } from "../core/sim";
import { JOBS, jobsForTerritory } from "../core/jobs";
import { TERRITORIES, fareTo, getTerritory, travelSeconds } from "../core/geo";
import { formatDuration, formatHavanaDate, formatHavanaTime } from "../core/clock";
import type { Snapshot } from "./WorldCanvas";

export type PhoneApp =
  | "inicio"
  | "perfil"
  | "banco"
  | "trabajo"
  | "viajar"
  | "ayuda"
  | "ajustes";

interface Props {
  world: GameWorld;
  snap: Snapshot;
  app: PhoneApp;
  onApp: (app: PhoneApp) => void;
  onRun: (action: () => ActionResult) => void;
  onClose: () => void;
  onReset: () => void;
}

const APP_META: Array<{ id: PhoneApp; label: string; icon: string }> = [
  { id: "inicio", label: "Inicio", icon: "◈" },
  { id: "perfil", label: "Mi perfil", icon: "☺" },
  { id: "banco", label: "Banco", icon: "▤" },
  { id: "trabajo", label: "Trabajo", icon: "⚒" },
  { id: "viajar", label: "Viajar", icon: "➤" },
  { id: "ayuda", label: "Ayuda", icon: "?" },
  { id: "ajustes", label: "Ajustes", icon: "⚙" },
];

export function Phone({ world, snap, app, onApp, onRun, onClose, onReset }: Props) {
  const meta = APP_META.find((entry) => entry.id === app);

  return (
    <aside className="phone" aria-label="Teléfono del juego">
      <div className="phone-top">
        <span className="phone-time">{formatHavanaTime(snap.now)}</span>
        <span className="phone-status">CUBA · {snap.capital}</span>
        <button className="icon-button" onClick={onClose} aria-label="Cerrar teléfono">
          ✕
        </button>
      </div>

      {app === "inicio" ? (
        <div className="phone-body">
          <p className="phone-eyebrow">Teléfono de juego</p>
          <h2 className="phone-title">Buen día, {world.player.username}</h2>
          <div className="app-grid">
            {APP_META.filter((entry) => entry.id !== "inicio").map((entry) => (
              <button key={entry.id} className="app-tile" onClick={() => onApp(entry.id)}>
                <span className="app-icon">{entry.icon}</span>
                <span>{entry.label}</span>
              </button>
            ))}
          </div>
          <div className="disabled-apps">
            <span>Vivienda</span>
            <span>CADECA</span>
            <span>Revolico</span>
            <span>Social</span>
            <em>Próximamente</em>
          </div>
        </div>
      ) : (
        <div className="phone-body">
          <button className="phone-back" onClick={() => onApp("inicio")}>
            ← {meta ? meta.label : "Inicio"}
          </button>
          {app === "perfil" && <ProfileApp world={world} snap={snap} />}
          {app === "banco" && <BankApp world={world} snap={snap} />}
          {app === "trabajo" && <WorkApp world={world} snap={snap} onRun={onRun} />}
          {app === "viajar" && <TravelApp world={world} snap={snap} onRun={onRun} />}
          {app === "ayuda" && <HelpApp />}
          {app === "ajustes" && <SettingsApp snap={snap} onReset={onReset} />}
        </div>
      )}
    </aside>
  );
}

function ProfileApp({ world, snap }: { world: GameWorld; snap: Snapshot }) {
  const origin = getTerritory(world.player.originTerritoryId);
  return (
    <>
      <h3 className="section-title">Mi perfil</h3>
      <dl className="data-list">
        <div>
          <dt>Nombre visible</dt>
          <dd>{world.player.username}</dd>
        </div>
        <div>
          <dt>Provincia de origen</dt>
          <dd>{origin.name}</dd>
        </div>
        <div>
          <dt>Ubicación actual</dt>
          <dd>
            {snap.capital} · {snap.territoryName}
          </dd>
        </div>
        <div>
          <dt>Empleo</dt>
          <dd>{snap.jobTitle ?? "Sin empleo"}</dd>
        </div>
        <div>
          <dt>Turnos trabajados</dt>
          <dd>{snap.shifts}</dd>
        </div>
        <div>
          <dt>Viajes</dt>
          <dd>{snap.trips}</dd>
        </div>
      </dl>
      <h4 className="mini-title">Estado vital (ficticio)</h4>
      <Meter label="Energía" value={snap.energy} tone="energy" />
      <Meter label="Ánimo" value={snap.mood} tone="mood" />
      <Meter label="Salud" value={snap.health} tone="health" />
      <p className="fineprint">
        Salud y ánimo son atributos de juego, no diagnósticos médicos. No se publican tus datos
        privados.
      </p>
    </>
  );
}

function BankApp({ world, snap }: { world: GameWorld; snap: Snapshot }) {
  const reconcile = world.reconcile();
  const transactions = world.transactions.slice(0, 8);
  return (
    <>
      <h3 className="section-title">Némesis Bank</h3>
      <div className="balance-card">
        <span className="balance-label">Cuenta CUP · disponible</span>
        <strong className="balance">{formatCup(snap.balanceMinor)}</strong>
        <span className="balance-note">Prototipo local · dinero ficticio</span>
      </div>
      <div className={`ledger-badge ${reconcile.ok ? "ok" : "bad"}`}>
        {reconcile.ok ? "Libro cuadrado (doble partida)" : "Descuadre contable detectado"}
      </div>
      <h4 className="mini-title">Movimientos recientes</h4>
      {transactions.length === 0 ? (
        <p className="fineprint">Todavía no hay movimientos.</p>
      ) : (
        <ul className="tx-list">
          {transactions.map((tx) => {
            const amount = tx.postings
              .filter((posting) => posting.accountId === "acct:player:me")
              .reduce((total, posting) => total + posting.amountMinor, 0);
            return (
              <li key={tx.id}>
                <div>
                  <span>{tx.memo}</span>
                  <small>
                    {formatHavanaDate(tx.at)} · {formatHavanaTime(tx.at)}
                  </small>
                </div>
                <strong className={amount >= 0 ? "positive" : "negative"}>
                  {amount >= 0 ? "+" : ""}
                  {formatCup(amount)}
                </strong>
              </li>
            );
          })}
        </ul>
      )}
    </>
  );
}

function WorkApp({
  world,
  snap,
  onRun,
}: {
  world: GameWorld;
  snap: Snapshot;
  onRun: (action: () => ActionResult) => void;
}) {
  const territoryIndex = TERRITORIES.findIndex((entry) => entry.id === snap.territoryId);
  const offers = jobsForTerritory(Math.max(0, territoryIndex));
  const job = world.job;
  const shiftRemaining = snap.shiftEndsAt ? Math.max(0, (snap.shiftEndsAt - snap.now) / 1000) : 0;
  const shiftTotal = job ? job.durationSeconds : 1;

  return (
    <>
      <h3 className="section-title">Trabajo</h3>
      {job ? (
        <div className="job-card">
          <strong>{job.title}</strong>
          <span>{job.employer}</span>
          <span className="fineprint">
            Paga {formatCup(job.payMinor)} por turno · coste {job.energyCost} de energía
          </span>
          {snap.shiftEndsAt ? (
            <div className="progress-block">
              <span>Turno en curso…</span>
              <div className="progress">
                <div
                  className="progress-fill"
                  style={{
                    width: `${Math.min(100, Math.max(0, (1 - shiftRemaining / shiftTotal) * 100))}%`,
                  }}
                />
              </div>
              <small>{formatDuration(shiftRemaining)}</small>
            </div>
          ) : (
            <button
              className="primary-button"
              disabled={!snap.atWorkplace}
              onClick={() => onRun(() => world.startShift(Date.now()))}
            >
              {snap.atWorkplace ? "Trabajar turno" : "Ve a tu centro de trabajo"}
            </button>
          )}
        </div>
      ) : (
        <p className="fineprint">
          No tienes contrato. Ve al Órgano de Trabajo y solicita una vacante.
        </p>
      )}

      <h4 className="mini-title">Vacantes del territorio</h4>
      <ul className="job-list">
        {offers.map((offer) => {
          const known = JOBS.find((entry) => entry.id === offer.id);
          return (
            <li key={offer.id}>
              <div>
                <strong>{offer.title}</strong>
                <span>{offer.employer}</span>
                <small>{offer.description}</small>
                <small>
                  {formatCup(offer.payMinor)} · {offer.durationSeconds} s de prototipo
                </small>
              </div>
              <button
                className="ghost-button"
                disabled={!snap.atEmployment || Boolean(known && job?.id === known.id)}
                onClick={() => onRun(() => world.applyForJob(offer.id, Date.now()))}
              >
                {job?.id === offer.id ? "Contratado" : snap.atEmployment ? "Solicitar" : "Ve al Órgano"}
              </button>
            </li>
          );
        })}
      </ul>
    </>
  );
}

function TravelApp({
  world,
  snap,
  onRun,
}: {
  world: GameWorld;
  snap: Snapshot;
  onRun: (action: () => ActionResult) => void;
}) {
  const from = getTerritory(snap.territoryId);
  const travelRemaining = snap.travelEndsAt ? Math.max(0, (snap.travelEndsAt - snap.now) / 1000) : 0;
  const travelTotal = snap.travelTo ? travelSeconds(from, getTerritory(snap.travelTo)) : 1;

  return (
    <>
      <h3 className="section-title">Viajes</h3>
      {snap.travelEndsAt ? (
        <div className="job-card">
          <strong>En ruta a {snap.travelTo ? getTerritory(snap.travelTo).capital : ""}</strong>
          <div className="progress">
            <div
              className="progress-fill"
              style={{
                width: `${Math.min(100, Math.max(0, 100 - (travelRemaining / travelTotal) * 100))}%`,
              }}
            />
          </div>
          <small>{formatDuration(travelRemaining)} restantes</small>
        </div>
      ) : (
        <p className="fineprint">
          {snap.atTerminal
            ? "Estás en la terminal. Elige destino; el pasaje se cobra al confirmar."
            : "Para viajar debes estar en la Terminal de Ómnibus del distrito."}
        </p>
      )}

      <ul className="travel-list">
        {TERRITORIES.map((territory) => {
          const isCurrent = territory.id === snap.territoryId;
          const fare = fareTo(from, territory);
          const seconds = travelSeconds(from, territory);
          return (
            <li key={territory.id}>
              <div>
                <strong style={{ color: territory.accent }}>{territory.name}</strong>
                <small>
                  {territory.capital} · {formatCup(fare)} · {formatDuration(seconds)}
                </small>
              </div>
              <button
                className="ghost-button"
                disabled={isCurrent || !snap.atTerminal || Boolean(snap.travelEndsAt)}
                onClick={() => onRun(() => world.travel(territory.id, Date.now()))}
              >
                {isCurrent ? "Aquí" : "Viajar"}
              </button>
            </li>
          );
        })}
      </ul>
      <p className="fineprint">
        Duraciones y tarifas son valores de prueba del prototipo, no horarios reales.
      </p>
    </>
  );
}

function HelpApp() {
  return (
    <>
      <h3 className="section-title">Cómo jugar</h3>
      <ol className="help-list">
        <li>Muévete con WASD, flechas o tocando el mapa.</li>
        <li>Acércate a un edificio y pulsa la acción contextual (o E).</li>
        <li>Consulta el banco desde el teléfono: cada movimiento queda en el libro.</li>
        <li>Consigue empleo en el Órgano de Trabajo y trabaja un turno.</li>
        <li>Viaja desde la Terminal a cualquiera de los 16 territorios.</li>
      </ol>
      <h4 className="mini-title">Descanso</h4>
      <p className="fineprint">
        La cama recupera el 100% hasta tres veces al día. La siesta dura 30 segundos reales y
        recupera energía parcial; nunca adelanta el reloj del mundo.
      </p>
      <h4 className="mini-title">Alcance de esta versión</h4>
      <p className="fineprint">
        Prototipo local: no hay servidor, multijugador, pagos ni cuentas reales. CUP es dinero
        ficticio y no tiene valor externo. Los saldos viven en este navegador.
      </p>
    </>
  );
}

function SettingsApp({ snap, onReset }: { snap: Snapshot; onReset: () => void }) {
  return (
    <>
      <h3 className="section-title">Ajustes</h3>
      <dl className="data-list">
        <div>
          <dt>Partida</dt>
          <dd>Guardado local</dd>
        </div>
        <div>
          <dt>Hora de Cuba</dt>
          <dd>{formatHavanaTime(snap.now)}</dd>
        </div>
        <div>
          <dt>Versión</dt>
          <dd>0.1.0 · F2 vertical slice</dd>
        </div>
      </dl>
      <button className="danger-button" onClick={onReset}>
        Borrar partida y empezar de nuevo
      </button>
      <p className="fineprint">
        Esto elimina el personaje y su libro contable de este navegador. No afecta a ningún
        servidor.
      </p>
    </>
  );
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
