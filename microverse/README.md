# NEMESIS MICROVERSE v0.1.0

Primer laboratorio experimental del proyecto **NEMESIS-MCA**: un mundo
virtual 2D pequeño habitado por dos inteligencias artificiales
independientes (**NEMESIS-A01** y **NEMESIS-A02**) que perciben de forma
parcial, recuerdan, se comunican mediante símbolos emergentes y aprenden de
su experiencia.

> **Advertencia científica.** MICROVERSE es un instrumento de investigación,
> no una demostración de inteligencia ni de conciencia. Las variables
> afectivas son simulaciones instrumentales. Las convenciones simbólicas que
> emergen son utilitarias, no un lenguaje natural. Véase
> `MICROVERSE_EXPERIMENTAL_REPORT.md` para el detalle de qué se midió, qué
> funcionó y qué fracasó.

## Requisitos

- Python 3.9+ (desarrollado y validado con 3.12).
- **Cero dependencias externas**: solo biblioteca estándar (`sqlite3`,
  `http.server`, `random`, `json`...). Se ejecuta íntegramente en CPU local,
  sin servicios de pago y sin descargas.
- Navegador moderno solo para la interfaz de observación (opcional).

## Inicio rápido

```bash
cd microverse

# 1) Suite de pruebas automatizadas (28 pruebas, ~2 s)
python3 scripts/run_tests.py

# 2) Interfaz de observación (mundo, mentes, mensajes, memorias, relaciones)
python3 scripts/serve.py --seed 42 --port 8710
#    abrir http://localhost:8710

# 3) Batería científica completa (Pruebas 1-10 + memoria A-E + corrida larga)
python3 scripts/run_experiments.py            # o: --only T01,T02,...

# 4) Simulación headless con informe de capacidades
python3 scripts/run_simulation.py --seed 42 --ticks 9000
```

## Qué contiene

| Componente | Ubicación |
|---|---|
| Mundo 2D (regiones, obstáculos, objetos, recursos, reloj, eventos, semillas) | `src/nemesis/world.py` |
| Percepción parcial (radio, ruido, prueba de fuga) | `src/nemesis/perception.py` |
| Memoria persistente SQLite (episódica/semántica/procedimental/social) | `src/nemesis/memory.py` |
| Arquitectura cognitiva + motor tabular Q | `src/nemesis/cognitive.py` |
| Agente: identidad, estados internos, relaciones, mapa cognitivo | `src/nemesis/agent.py` |
| Juego de señales (8 símbolos arbitrarios, políticas directa/factorizada) | `src/nemesis/language.py` |
| Evolución: herencia generacional y transferencia colectiva | `src/nemesis/evolution.py` |
| Simulador: bucle determinista, expansión por capacidades, propuestas sandbox | `src/nemesis/simulator.py` |
| Sistema científico de experimentación (batería T01-T10, M01, S01) | `src/nemesis/experiments.py` |
| Adaptador OPCIONAL de Ollama (no requerido, no descarga nada) | `src/nemesis/ollama_adapter.py` |
| Interfaz de observación (HTML Canvas + API local) | `web/`, `scripts/serve.py` |
| Suite de pruebas automatizadas | `tests/test_suite.py` |
| Documentación | `docs/` |
| Informe experimental | `../MICROVERSE_EXPERIMENTAL_REPORT.md` |
| Resultados cuantitativos | `results/*.json`, `results/SUMMARY.md` |

## Documentación

- `docs/ARCHITECTURE.md` — arquitectura, contratos entre módulos, esquema de
  datos y modelo de seguridad experimental.
- `docs/DECISIONS.md` — registro de decisiones técnicas (ADRs) con su
  justificación, incluidas las decisiones tomadas tras hallazgos negativos.
- `docs/EXPERIMENTS.md` — protocolo experimental, definición de cada métrica
  y cómo reproducir cada prueba.
- `docs/PROPOSAL_V02.md` — propuesta técnica para la siguiente versión.
- `results/SUMMARY.md` — tablas cuantitativas de toda la batería.

Los JSON crudos por semilla (`results/T*.json`, `M01.json`, `S01.json`) se
regeneran con `python3 scripts/run_experiments.py`; el resumen compacto
versionado está en `results/battery_digest.json`. Una captura de la interfaz
acompaña al paquete de entrega (no se versiona el binario en el repositorio).

## Principios

- La lógica manda; el render es presentación (simulación 100 % headless).
- Determinismo por semilla; misma semilla ⇒ misma trayectoria (verificado
  por prueba automatizada).
- El mundo tiene la verdad; las mentes solo tienen creencias. Ninguna mente
  recibe el estado global: solo observaciones parciales.
- Resultados medidos separados de hipótesis; los resultados negativos se
  conservan y se documentan.
- Consumo mínimo: ~2 200 ticks/s en un núcleo con memoria y lenguaje activos
  (véase T10 en el informe).

## Relación con NEMESIS-MCA

MICROVERSE implementa los principios del Documento 4 (mundo virtual) en su
variante mínima Python: percepción limitada con prueba de fuga, determinismo,
persistencia, NPCs de coste ≈ 0 (aquí, ambos agentes son mentes completas).
No sustituye la futura arquitectura Godot del proyecto principal: es su
banco de pruebas conceptual y su primer laboratorio medible.
