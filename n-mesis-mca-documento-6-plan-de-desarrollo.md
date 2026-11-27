# Documento 6 — Plan de desarrollo

**Alcance:** llevar el diseño de los Documentos 2–5 a un prototipo ejecutable y medible, sin servicios de pago y sin GPU dedicada.
Todas las duraciones son **[EST]** para una persona a tiempo parcial (≈20 h/semana) o dos a tiempo reducido. No son compromisos.

---

## 1. Pila tecnológica

| Capa | Elección | Versión | Licencia verificada | Motivo |
|---|---|---|---|---|
| Simulación | Godot Engine 4.x | 4.4+ | MIT (godotengine.org/license) | 2D, headless, editor libre, comunidad grande |
| Núcleo | Python | 3.12+ | PSF License | ecosistema científico, legibilidad |
| Tensores | PyTorch (CPU) | 2.x | BSD-3-Clause (github.com/pytorch/pytorch/LICENSE) | GRU pequeña, autograd, sin GPU |
| Álgebra | NumPy | 2.x | BSD-3-Clause | operaciones base |
| Persistencia | SQLite | 3.45+ | Dominio público (sqlite.org/copyright) | cero administración, transaccional |
| Grafo | tablas SQL + código propio | — | — | evitar dependencia; el grafo es pequeño |
| Pruebas | pytest | 8.x | MIT | estándar |
| Formato | JSON Lines + TOML | — | — | legible, depurable |
| Transporte | `socket` + `json` (stdlib) | — | PSF | sin dependencias, sin licencias cruzadas |

### 1.1 Dependencias rechazadas y por qué

| Rechazada | Motivo |
|---|---|
| LLM local (llama.cpp, transformers) | coste, licencias de pesos, no necesario para la hipótesis |
| ZeroMQ | dependencia nativa y licencia MPL que complica la distribución; un socket basta |
| Motor 3D (Unity, Unreal) | sobredimensionado; licencias y tamaño |
| Redis/Postgres | servicio externo; SQLite cubre el MVP |
| Weights & Biases / servicios de tracking | servicio de pago o en la nube; se usa JSONL local |
| Frameworks de agentes (LangChain y similares) | abstracción innecesaria; oculta el bucle que queremos medir |

**Política de dependencias:** cada nueva dependencia requiere (a) licencia compatible con MIT/GPL del proyecto, (b) justificación escrita, (c) alternativa evaluada. Se registran en `THIRD-PARTY.md` con nombre, versión, licencia y URL.

### 1.2 Licencia del proyecto

Se propone **Apache-2.0** para el código propio (compatible con MIT, BSD y dominio público de las dependencias; incluye concesión de patentes). Los assets gráficos deben ser propios o CC0; **no** se usarán assets con licencia no comercial.

---

## 2. Estructura del repositorio (propuesta, no creada)

```
nemesis/
  README.md
  THIRD-PARTY.md
  LICENSE
  pyproject.toml
  config/
    default.toml
    worlds/barrio_alameda.toml
  world/                     # proyecto Godot
    project.godot
    scenes/
    scripts/
    assets/                  # pixel art propio o CC0
  brain/
    kernel/                  # ciclo cognitivo, bus de eventos
    perception/              # S1
    workspace/               # S2, M1
    memory/                  # M2-M5
    predictor/               # P1
    metabolism/              # C1
    curiosity/               # C2
    planner/                 # C3
    growth/                  # C4
    introspection/           # C5
    consolidation/           # C6
    safety/                  # A1 y envoltura
  bridge/                    # protocolo JSONL
  experiments/
    e01_vocabulary/ ...
    harness/                 # runner, semillas, métricas
  tests/
  docs/                      # estos documentos
```

Separación estricta: `brain/` no importa nada de `world/`; solo conoce el protocolo. Esto permite probar el cerebro con un mundo simulado en memoria (tests rápidos) y evita acoplamiento.

---

## 3. Fases

### F0 — Fundación (2 semanas)
**Objetivo:** esqueleto ejecutable y medible.
- Repositorio, licencia, `THIRD-PARTY.md`.
- Puente TCP con `ping/pong` y validación de esquema.
- Mundo mínimo: una habitación, un objeto, un NPC.
- Medidor de recursos (CPU, RSS, latencia) desde el primer día.
**Hito H0:** `make demo` abre el mundo, el cerebro se conecta, ejecuta `look_at` y `take`, y se registra una traza. **Verificación:** test de integración que falla si el cerebro recibe datos no percibidos.

### F1 — Percepción y memoria episódica (4 semanas)
- S1 con FOV, oclusión y audición.
- M2 con escritura/lectura y FTS5.
- Test de fuga de información (E10).
**Hito H1:** 1 h virtual genera ≥ 50 episodios consultables; E10 con AUC ≤ 0,55.

### F2 — Predictor y pizarra (4 semanas)
- P1 (ensemble 4×GRU-64), entrenamiento por lotes en CPU.
- S2 + M1 con capacidad 7 y decaimiento.
- Métricas de sorpresa e incertidumbre.
**Hito H2:** error de predicción de evento por debajo del baseline de frecuencia en el 80 % de las ventanas; latencia p95 < 80 ms.

### F3 — Memoria semántica, procedimental y social (5 semanas)
- M3 con procedencia y contradicciones.
- M4 con intérprete DSL y 12 habilidades.
- M5 con fiabilidad por agente.
**Hito H3:** E1 y E2 ejecutados de punta a punta con resultados numéricos; B1 implementado como comparación.

### F4 — Metabolismo y curiosidad (5 semanas)
- C1 con knapsack + bandit y calibración de costos.
- C2 con mapa de competencia y VoI.
- Registro de coste estimado vs. medido.
**Hito H4:** E4 con las cuatro condiciones. **Puerta de decisión:** si C1 no supera al presupuesto fijo, se elimina y se documenta (no se pospone).

### F5 — Planificación, crecimiento e introspección (6 semanas)
- C3 con tres niveles y profundidad adaptativa.
- C4 con bootstrap y poda.
- C5 con monitores y repertorio cerrado.
**Hito H5:** E6 con ≥ 70 % de módulos significativos o revisión explícita del criterio.

### F6 — Consolidación (4 semanas)
- C6 con replay priorizado, MDL, contrafactuales y detección de explotación.
- Sueño ligado al ciclo día/noche.
**Hito H6:** E7 con y sin sueño; decisión sobre mantener, reducir o eliminar.

### F7 — Campaña experimental y redacción (8 semanas)
- E5 (retención larga), E8 (contradicción), E9 (eficiencia).
- B2 (PPO MLP) y B4 (memoria plana).
- Informe con todos los seeds, tablas y figuras.
**Hito H7:** informe reproducible con `reproduce.sh` y Conclusiones.

**Total [EST]: 38 semanas** (≈9 meses a tiempo parcial). Ruta crítica: F1 → F2 → F3 → F4 → F7.

---

## 4. Dependencias entre fases

```
F0 ──▶ F1 ──▶ F2 ──▶ F3 ──▶ F4 ──▶ F5 ──▶ F6 ──▶ F7
        │      │      │      │
        └──────┴──────┴──────┴──▶ (E10, E1, E2 disponibles antes)
```

- F5 no puede empezar sin F3 (necesita habilidades y creencias).
- F6 necesita F2 (predictor) y F3 (episodios).
- F7 necesita todo, pero E9 y E10 se pueden ejecutar antes.

**Regla:** ninguna fase se declara cerrada sin su hito verificado por un test automatizado, no por inspección visual.

---

## 5. Recursos

### 5.1 Hardware

| Perfil | Especificación | Uso |
|---|---|---|
| Desarrollo | 4–8 núcleos, 16 GB, sin GPU | escribir, probar, ejecutar E1–E4 |
| Mínimo de validación | 4 núcleos, 8 GB, sin GPU | E9 obligatorio |
| Almacenamiento | 20 GB libres | código, bases, trazas, vídeos |

### 5.2 Software

Coste de licencias: **0**. Todo es software libre o de dominio público. No hay APIs, suscripciones ni GPU en la nube.

### 5.3 Personas (roles mínimos)

| Rol | Dedicación | Responsabilidad |
|---|---|---|
| Ingeniería de simulación | 0,5 | Godot, mundo, percepción |
| Ingeniería cognitiva | 1,0 | núcleo, memoria, metabolismo |
| Análisis de datos | 0,25 | métricas, estadística, informes |
| Revisión externa | ocasional | auditar sesgos y conclusiones |

Una sola persona puede cubrir los tres primeros roles, a costa de duplicar el calendario.

### 5.4 Presupuesto monetario [EST]

| Concepto | Coste |
|---|---|
| Software | 0 € |
| Hardware (si no se tiene) | 0–700 € (equipo de segunda mano) |
| Dominio/publicación | 0–15 €/año (opcional) |
| **Total mínimo** | **0 €** |

---

## 6. Riesgos

| ID | Riesgo | Prob. | Impacto | Mitigación | Señal temprana |
|---|---|---|---|---|---|
| R1 | El mundo consume más de lo previsto | Media | Alto | headless, tick fijo, perfilado desde F0 | CPU > 30 % a 60× |
| R2 | El predictor no converge | Media | Alto | bajar tamaño, features estructuradas, aceptar menor precisión | error plano tras 10 h |
| R3 | El metabolizador no aporta | Alta | Medio | puerta F4, eliminar sin drama | E4 nulo |
| R4 | Crecimiento descontrolado | Media | Alto | techo duro `M_max` + poda | módulos > 12 |
| R5 | Olvido catastrófico | Alta | Alto | replay obligatorio, fases de E5 | caída > 30 % |
| R6 | Fuga de información | Media | Crítico | E10 en CI | AUC > 0,55 |
| R7 | Antropomorfización del evaluador | Alta | Medio | métricas automáticas, revisión ciega | informes “parece que…” |
| R8 | Deriva de alcance | Alta | Medio | documentos congelados, cambios versionados | nuevas features sin experimento |
| R9 | Pérdida de datos | Baja | Alto | guardado atómico, backups diarios | fallo de integridad |
| R10 | Solapamiento con trabajo previo | Media | Medio | protocolo de novedad (Doc. 1 §7) | resultado ya publicado |

**R6 es crítico:** si hay fuga, todo el programa es inválido. Se comprueba en cada integración continua.

---

## 7. Puertas de decisión (go/no-go)

| Puerta | Cuándo | Pregunta | Si la respuesta es no |
|---|---|---|---|
| G1 | Fin de F1 | ¿La percepción es limpia y el mundo corre a 60×? | recortar mundo, no el test |
| G2 | Fin de F2 | ¿El predictor supera al baseline trivial? | reducir alcance del predictor |
| G3 | Fin de F4 | ¿El metabolismo supera al presupuesto fijo? | eliminarlo y seguir con B3 |
| G4 | Fin de F5 | ¿El crecimiento es selectivo? | congelar módulos, cerrar crecimiento |
| G5 | Fin de F6 | ¿El sueño aporta? | reducirlo a replay en línea |
| G6 | Fin de F7 | ¿H1 se sostiene? | publicar resultado negativo y la versión reducida |

Ninguna puerta se salta “para ver si al final sale”. Saltarse una puerta invalida el informe.

---

## 8. Hitos verificables (resumen)

| Hito | Criterio medible | Artefacto |
|---|---|---|
| H0 | demo integrada + test de percepción | vídeo de 30 s + log |
| H1 | 50 episodios/h y E10 ≤ 0,55 | `nemo.db` + informe |
| H2 | error < baseline en 80 % ventanas | tabla de métricas |
| H3 | E1 y E2 completos | resultados + B1 |
| H4 | E4 con 4 condiciones | decisión escrita sobre C1 |
| H5 | E6 con IC | registro de módulos |
| H6 | E7 con y sin sueño | comparación |
| H7 | informe con todos los seeds | PDF + `reproduce.sh` |

---

## 9. Estrategia de pruebas

- **Unitarias**: DSL, knapsack, recuperación, MDL, calibración.
- **Integración**: puente, reconexión, guardado/carga, tick obsoleto.
- **Propiedad**: el cerebro nunca recibe entidades fuera de FOV (generativo).
- **Regresión de rendimiento**: umbral de latencia p95 y RSS en CI (falla el build si se degrada > 20 %).
- **Experimental**: cada experimento es un test que produce una tabla; si no produce tabla, no es experimento.

Cobertura objetivo: no se persigue un porcentaje; se exige que cada regla del Documento 2 §11.2 tenga un test que la dispare.

---

## 10. Documentación y gobernanza

- Los Documentos 1–7 son la especificación. Cambiar una decisión fundamental exige (a) motivo, (b) evidencia o experimento, (c) nueva versión del documento.
- `DECISIONS.md`: registro de decisiones con fecha, alternativa descartada y motivo.
- `EXPERIMENTS.md`: registro de cada ejecución con su resultado, incluido lo que falló.
- Nada se borra: los fracasos se archivan.

---

## 11. Qué no se hará en esta fase

- No se implementa nada hasta aprobar el MVP (Documento 7).
- No se usan modelos preentrenados.
- No se añaden gráficos 3D, voces sintéticas ni animaciones complejas.
- No se publica ni se despliega nada.
- No se amplía el mundo hasta que E1–E4 pasen.

---

## 12. Estimación de esfuerzo por componente [EST]

| Componente | Semanas-persona | Complejidad |
|---|---|---|
| Puente + protocolo | 1 | baja |
| Mundo mínimo + percepción | 4 | media |
| Memoria (M2–M5) | 4 | media |
| Predictor | 3 | media |
| Metabolismo | 2 | media |
| Curiosidad | 2 | media |
| Planificador | 3 | alta |
| Crecimiento | 2 | alta |
| Introspección | 2 | media |
| Consolidación | 3 | alta |
| Arnés experimental | 3 | media |
| **Total** | **29** | — |

La diferencia con las 38 semanas del calendario corresponde a integración, depuración y redacción, que siempre se subestiman.
