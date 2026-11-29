/* NEMESIS MICROVERSE — interfaz de observación (Canvas, sin dependencias). */
"use strict";

const CELL = 32;
const COLORS = {
  floor: "#23262e", wall: "#4a4f5c",
  food: "#5ec26a", water: "#4f9cf0", mineral: "#b06fe8",
  locked: "#15171d", unknown: "#101216",
  a1: "#ffb347", a2: "#39d0d8", grid: "#2e323c",
};
let state = null;
let researcher = true;
let commHistory = [];
let perfHistory = [];

const $ = (id) => document.getElementById(id);

async function api(path, body) {
  const opts = body
    ? {method: "POST", headers: {"Content-Type": "application/json"},
       body: JSON.stringify(body)}
    : {};
  const r = await fetch(path, opts);
  return r.json();
}

/* ------------------------------------------------------------------ */
function drawWorld() {
  const cv = $("world"), ctx = cv.getContext("2d");
  const w = state.world;
  ctx.fillStyle = "#0d0e12";
  ctx.fillRect(0, 0, cv.width, cv.height);
  const offX = 12, offY = 12;
  for (let y = 0; y < w.size; y++) {
    for (let x = 0; x < w.size; x++) {
      let cellType = w.cells[y][x];
      const region = w.regions.find((r) =>
        x >= r.x0 && x <= r.x1 && y >= r.y0 && y <= r.y1);
      const locked = region && !region.unlocked;
      ctx.fillStyle = locked ? COLORS.locked
        : (cellType === "wall" ? COLORS.wall : COLORS.floor);
      ctx.fillRect(offX + x * CELL, offY + y * CELL, CELL - 1, CELL - 1);
      if (locked && (x + y) % 4 === 0) {
        ctx.fillStyle = "#2a2d38";
        ctx.fillRect(offX + x * CELL + 6, offY + y * CELL + 6, 4, 4);
      }
    }
  }
  // objetos
  for (const o of w.objects) {
    if (!o.available) continue;
    ctx.beginPath();
    ctx.fillStyle = COLORS[o.type] || "#999";
    if (o.type === "food") {
      ctx.arc(offX + o.x * CELL + CELL / 2, offY + o.y * CELL + CELL / 2, 6, 0, 7);
      ctx.fill();
    } else if (o.type === "water") {
      ctx.fillRect(offX + o.x * CELL + 8, offY + o.y * CELL + 12, 14, 10);
    } else {
      ctx.moveTo(offX + o.x * CELL + CELL / 2, offY + o.y * CELL + 8);
      ctx.lineTo(offX + o.x * CELL + CELL - 8, offY + o.y * CELL + CELL - 8);
      ctx.lineTo(offX + o.x * CELL + 8, offY + o.y * CELL + CELL - 8);
      ctx.closePath();
      ctx.fill();
    }
  }
  // agentes
  const names = ["A01", "A02"];
  Object.entries(w.agents).forEach(([id, pos], i) => {
    const x = offX + pos[0] * CELL, y = offY + pos[1] * CELL;
    ctx.fillStyle = id.includes("A01") ? COLORS.a1 : COLORS.a2;
    ctx.fillRect(x + 6, y + 6, CELL - 13, CELL - 13);
    ctx.fillStyle = "#101216";
    ctx.font = "9px monospace";
    ctx.fillText(names[i] || id.slice(-3), x + 8, y + CELL - 9);
    // radio de visión
    const r = (state.agents.find((a) => a.id === id) || {}).vision || 2;
    ctx.strokeStyle = id.includes("A01") ? "rgba(255,179,71,.25)" : "rgba(57,208,216,.25)";
    ctx.strokeRect(x - (r - 0.5) * CELL, y - (r - 0.5) * CELL,
                   (2 * r + 1) * CELL - 1, (2 * r + 1) * CELL - 1);
  });
}

/* Vista parcial de un agente: su mapa cognitivo (sin verdad global). */
function drawAgentView(canvasId, agentId) {
  const cv = $(canvasId), ctx = cv.getContext("2d");
  ctx.fillStyle = "#0d0e12";
  ctx.fillRect(0, 0, cv.width, cv.height);
  if (!state || !state.cognitive_maps) return;
  const w = state.world;
  const cmap = state.cognitive_maps[agentId] || {};
  const scale = 20, offX = 6, offY = 6;
  for (let y = 0; y < w.size; y++) {
    for (let x = 0; x < w.size; x++) {
      const info = cmap[`${x},${y}`];
      ctx.fillStyle = !info ? COLORS.unknown
        : (info.cell === "wall" ? COLORS.wall : COLORS.floor);
      ctx.fillRect(offX + x * scale, offY + y * scale, scale - 1, scale - 1);
      if (info && info.obj) {
        ctx.fillStyle = COLORS[info.obj] || "#999";
        ctx.fillRect(offX + x * scale + 6, offY + y * scale + 6, 7, 7);
      }
    }
  }
  const pos = w.agents[agentId];
  if (pos) {
    ctx.fillStyle = agentId.includes("A01") ? COLORS.a1 : COLORS.a2;
    ctx.fillRect(offX + pos[0] * scale + 4, offY + pos[1] * scale + 4, 11, 11);
  }
  ctx.fillStyle = "#8b93a7";
  ctx.font = "9px monospace";
  const known = Object.keys(cmap).length;
  ctx.fillText(`conocidas: ${known}/${w.size * w.size}`, 8, cv.height - 6);
}

/* ------------------------------------------------------------------ */
function bar(label, value, color) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  return `<div class="bar-row"><span class="bar-label">${label}</span>
    <div class="bar"><div class="bar-fill" style="width:${pct}%;background:${color}"></div></div>
    <span class="bar-val">${pct}%</span></div>`;
}

function renderAgents() {
  const el = $("agents");
  el.innerHTML = state.agents.map((a) => {
    const i = a.internal;
    let rel = "";
    for (const [other, r] of Object.entries(i.relations || {})) {
      rel += `<div class="rel-mini">→ ${other.slice(-3)}:
        conf ${Math.round(r.trust * 100)}% · afín ${Math.round(r.affinity * 100)}%</div>`;
    }
    return `<div class="agent-card">
      <h3>${a.id}</h3>
      ${bar("energía", i.energy, "#5ec26a")}
      ${bar("curiosidad", i.curiosity, "#e8c06f")}
      ${bar("frustración", i.frustration, "#e86f6f")}
      ${bar("satisfacción", i.satisfaction, "#6fb7e8")}
      <div class="stats-mini">
        pos ${a.pos.join(",")} · map ${a.cognitive_map_size} celdas ·
        exp ${a.experience_count}
      </div>
      <div class="stats-mini">
        epi ${a.memory.counts.episodic} · sem ${a.memory.counts.semantic} ·
        soc ${a.memory.counts.social} · proc ${a.memory.counts.procedural}
      </div>${rel}
    </div>`;
  }).join("");
}

function renderMessages() {
  const el = $("messages");
  const msgs = (state.recent_messages || []).slice(0, 14).reverse();
  el.innerHTML = msgs.map((m) =>
    `<div class="msg ${m.success ? "ok" : "fail"}">
      <span class="t">t${m.tick}</span>
      <b>${m.sender.slice(-3)}→${m.receiver.slice(-3)}</b>
      símbolo <code>${m.symbol}</code> · elige <code>${m.choice}</code>
      ${m.success ? "✓" : "✗"}${m.train ? "" : " <i>(prueba)</i>"}
    </div>`).join("");
  const lang = state.language;
  if (lang) {
    $("comm-rate").textContent =
      `éxito ${(lang.success_rate * 100).toFixed(0)}% · rondas ${lang.rounds}`;
    $("comm-metrics").innerHTML =
      `estabilidad ${lang.symbol_stability === null ? "—" : (lang.symbol_stability * 100).toFixed(0)}% ·
       ambigüedad ${lang.symbol_ambiguity === null ? "—" : (lang.symbol_ambiguity * 100).toFixed(0)}% ·
       prueba ${lang.holdout_success_rate === null ? "—" : (lang.holdout_success_rate * 100).toFixed(0)}%`;
    commHistory.push(lang.success_rate);
    if (commHistory.length > 120) commHistory.shift();
    drawSpark($("comm-spark"), commHistory, 0, 1);
  }
}

function renderMemory() {
  const el = $("memory");
  el.innerHTML = Object.entries(state.semantic_facts || {}).map(([aid, facts]) =>
    `<div class="mem-agent"><h3>${aid}</h3>` +
    (facts.length === 0 ? "<div class='empty'>sin hechos aún</div>" :
      facts.slice(0, 6).map((f) =>
        `<div class="fact"><code>${f.key}</code>
         <span class="conf">conf ${(f.confidence * 100).toFixed(0)}%
         ${f.contradictions > 0 ? ` · ${f.contradictions} contradicciones` : ""}</span></div>`
      ).join("")) + "</div>").join("");
}

function renderRelations() {
  const el = $("relations");
  el.innerHTML = state.agents.map((a) => {
    const rels = Object.entries(a.internal.relations || {});
    if (!rels.length) return "";
    return rels.map(([other, r]) => {
      const src = a.id.slice(-3), dst = other.slice(-3);
      return `<div class="relation"><b>${src} → ${dst}</b>
        ${bar("confianza", r.trust, "#6fb7e8")}
        ${bar("afinidad", r.affinity, "#e86fa8")}
        ${bar("familiaridad", r.familiarity, "#9be86f")}</div>`;
    }).join("");
  }).join("") || "<div class='empty'>aún sin encuentros</div>";
}

function renderPerf() {
  const m = state.metrics;
  const f = m.foraging_success;
  const val = f["NEMESIS-A01"];
  if (val !== null && val !== undefined) {
    perfHistory.push(val);
    if (perfHistory.length > 120) perfHistory.shift();
  }
  drawSpark($("perf-spark"), perfHistory, 0, 1);
  $("perf-metrics").innerHTML = state.agents.map((a) =>
    `${a.id.slice(-3)}: forrajeo
     ${((m.foraging_success[a.id] ?? 0) * 100).toFixed(0)}% ·
     picks ${m.pick_ok[a.id] || 0} ✓ / ${m.pick_fail[a.id] || 0} ✗ ·
     energía ${((m.avg_energy[a.id] ?? 0) * 100).toFixed(0)}%`
  ).join("<br>");
}

function renderEvents() {
  const el = $("events");
  el.innerHTML = (state.recent_events || []).slice(0, 16).map((e) =>
    `<div class="ev"><span class="t">t${e.tick}</span> ${e.type}
     ${e.data && e.data.agent ? `<i>${String(e.data.agent).slice(-3)}</i>` : ""}</div>`
  ).join("");
}

function drawSpark(cv, data, min, max) {
  const ctx = cv.getContext("2d");
  ctx.clearRect(0, 0, cv.width, cv.height);
  ctx.fillStyle = "#101216";
  ctx.fillRect(0, 0, cv.width, cv.height);
  if (!data.length) return;
  // línea de azar
  const chanceY = cv.height - ((0.111 - min) / (max - min)) * cv.height;
  ctx.strokeStyle = "rgba(255,255,255,.15)";
  ctx.setLineDash([3, 3]);
  ctx.beginPath();
  ctx.moveTo(0, chanceY);
  ctx.lineTo(cv.width, chanceY);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.strokeStyle = "#39d0d8";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  data.forEach((v, i) => {
    const x = (i / Math.max(1, data.length - 1)) * (cv.width - 4) + 2;
    const y = cv.height - ((v - min) / (max - min)) * (cv.height - 6) - 3;
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  });
  ctx.stroke();
}

/* ------------------------------------------------------------------ */
async function refresh() {
  try {
    state = await api("/api/state");
  } catch (e) {
    return;
  }
  $("tick").textContent = state.tick;
  if (!researcher) {
    $("world-mode").textContent = "— vista parcial (cada mente)";
  } else {
    $("world-mode").textContent = "— verdad global (investigador)";
  }
  drawWorld();
  drawAgentView("view-a01", "NEMESIS-A01");
  drawAgentView("view-a02", "NEMESIS-A02");
  renderAgents();
  renderMessages();
  renderMemory();
  renderRelations();
  renderPerf();
  renderEvents();
}

function bindControls() {
  $("btn-start").onclick = () => api("/api/control", {cmd: "start"});
  $("btn-pause").onclick = () => api("/api/control", {cmd: "pause"});
  $("btn-step").onclick = () => api("/api/control", {cmd: "step", value: 1});
  $("btn-reset").onclick = () => {
    commHistory = [];
    perfHistory = [];
    api("/api/control", {cmd: "reset"});
  };
  $("speed").oninput = (e) => {
    $("speed-val").textContent = `${e.target.value} t/s`;
    api("/api/control", {cmd: "speed", value: +e.target.value});
  };
  $("seed").onchange = (e) => {
    commHistory = [];
    perfHistory = [];
    api("/api/control", {cmd: "seed", value: +e.target.value});
  };
  $("researcher").onchange = (e) => {
    researcher = e.target.checked;
    document.querySelectorAll(".view-box").forEach((el) =>
      el.style.display = researcher ? "" : "none");
  };
}

bindControls();
refresh();
setInterval(refresh, 700);
