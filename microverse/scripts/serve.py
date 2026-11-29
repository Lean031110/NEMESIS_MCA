#!/usr/bin/env python3
"""Interfaz de observación local de NEMESIS MICROVERSE.

Servidor HTTP (solo biblioteca estándar) que ejecuta la simulación en un
hilo y expone:

- GET  /                  -> interfaz HTML Canvas (vista de investigador)
- GET  /api/state         -> estado completo serializado (mundo, agentes,
                             mensajes, memorias, relaciones, métricas)
- POST /api/control       -> {cmd: start|pause|step|reset|speed|seed|tick_count}
- GET  /api/health        -> latido

La simulación corre headless en su propio hilo; esta interfaz solo LEE
estados serializados (la lógica manda, el render es presentación).

Uso:
    python3 scripts/serve.py --seed 42 --port 8710
"""
import argparse
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from nemesis.experiments import load_base_config          # noqa: E402
from nemesis.simulator import Simulator                   # noqa: E402

WEB_DIR = os.path.join(ROOT, "web")


class SimHost:
    """Ejecuta la simulación en segundo plano con control de velocidad."""

    def __init__(self, seed: int, db_path: str):
        self.lock = threading.RLock()
        self.seed = seed
        self.db_path = db_path
        self.speed = 10.0        # ticks por segundo
        self.running = False
        self.config = load_base_config()
        self.sim = Simulator(self.config, db_path, seed=seed)
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        last = time.perf_counter()
        acc = 0.0
        while True:
            now = time.perf_counter()
            dt = now - last
            last = now
            with self.lock:
                if self.running and self.speed > 0:
                    acc += dt * self.speed
                    steps = min(int(acc), 400)
                    acc -= steps
                    for _ in range(steps):
                        try:
                            self.sim.step()
                        except Exception as exc:  # nunca detiene el servidor
                            print(f"[host] error en paso: {exc}", file=sys.stderr)
                            self.running = False
                            break
                else:
                    acc = 0.0
            time.sleep(0.01)

    # ------------------- API de control ------------------- #
    def control(self, cmd: str, value=None):
        with self.lock:
            if cmd == "start":
                self.running = True
            elif cmd == "pause":
                self.running = False
            elif cmd == "step":
                for _ in range(int(value or 1)):
                    self.sim.step()
            elif cmd == "speed":
                self.speed = max(0.0, min(240.0, float(value)))
            elif cmd in ("reset", "seed"):
                if cmd == "seed":
                    self.seed = int(value)
                self.running = False
                self.sim.close()
                self.sim = Simulator(self.config, self.db_path, seed=self.seed)
            elif cmd == "tick_count":
                self.config["sim"]["max_ticks"] = int(value)
            else:
                raise ValueError(f"Comando desconocido: {cmd}")
            return self.status()

    def status(self) -> dict:
        return {"tick": self.sim.tick, "running": self.running,
                "speed": self.speed, "seed": self.seed}

    def state(self) -> dict:
        with self.lock:
            snap = self.sim.state_snapshot()
            # Mapas cognitivos para las vistas parciales de cada agente.
            snap["cognitive_maps"] = {
                a.id: {f"{x},{y}": info for (x, y), info in a.cognitive_map.items()}
                for a in self.sim.agents}
            snap["control"] = self.status()
            return snap

    def shutdown(self) -> None:
        with self.lock:
            self.running = False
            try:
                self.sim.close()
            except Exception:
                pass


HOST: SimHost = None  # type: ignore


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # silencioso
        pass

    def _send(self, code: int, payload, content_type="application/json"):
        body = (json.dumps(payload, ensure_ascii=False).encode()
                if not isinstance(payload, bytes) else payload)
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(WEB_DIR, "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/app.js":
            with open(os.path.join(WEB_DIR, "app.js"), "rb") as f:
                self._send(200, f.read(), "application/javascript; charset=utf-8")
        elif self.path == "/style.css":
            with open(os.path.join(WEB_DIR, "style.css"), "rb") as f:
                self._send(200, f.read(), "text/css; charset=utf-8")
        elif self.path == "/api/state":
            try:
                self._send(200, HOST.state())
            except Exception as exc:
                self._send(500, {"error": str(exc)})
        elif self.path == "/api/health":
            self._send(200, {"ok": True, "tick": HOST.sim.tick})
        else:
            self._send(404, {"error": "no encontrado"})

    def do_POST(self):
        if self.path == "/api/control":
            try:
                length = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(length) or b"{}")
                result = HOST.control(data.get("cmd"), data.get("value"))
                self._send(200, result)
            except Exception as exc:
                self._send(400, {"error": str(exc)})
        else:
            self._send(404, {"error": "no encontrado"})


def main():
    global HOST
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--port", type=int, default=8710)
    parser.add_argument("--db", default=os.path.join(ROOT, "data", "live.db"))
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.db), exist_ok=True)
    HOST = SimHost(seed=args.seed, db_path=args.db)
    server = ThreadingHTTPServer(("0.0.0.0", args.port), Handler)
    print(f"[MICROVERSE] Interfaz de observación:")
    print(f"  http://localhost:{args.port}   (semilla {args.seed}, base {args.db})")
    print("  Controles: iniciar/pausar/paso/reiniciar/velocidad/semilla")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        HOST.shutdown()
        print("\n[MICROVERSE] Servidor detenido.")


if __name__ == "__main__":
    main()
