# Documento 7 — Especificación del MVP

**Nombre: NÉMESIS-MVP-0 “El Patio”**
Objetivo único: **determinar si el aprendizaje acumulativo con parámetros acotados es observable y medible** en el menor sistema posible. No es una demo bonita; es un instrumento.

---

## 1. La pregunta que el MVP debe responder

> ¿Puede un agente con un núcleo neuronal fijo (≤ 300 k parámetros) mejorar de forma medible en tareas de denominación, predicción y recuperación a lo largo de 10 horas virtuales, y esa mejora depende de la memoria estructurada y del metabolismo?

Si la respuesta es **no**, no tiene sentido construir el mundo completo. Si es **sí**, el Documento 6 tiene una base empírica.

---

## 2. Alcance

### 2.1 Incluido

| Elemento | Detalle |
|---|---|
| Mundo | 1 casa (2 habitaciones) + patio, 6×6 tiles cada zona |
| Objetos | 10 tipos, 14 instancias |
| Personajes | madre (fiable, 80 %), hermano (menos fiable, 55 %), protagonista |
| Tiempo | ciclo día/noche simplificado, 1 h virtual = 30 s reales |
| Acciones | `move_to`, `look_at`, `take`, `drop`, `use`, `greet`, `ask`, `wait` (8) |
| Percepción | FOV 120°, radio 6, audición 4, oclusión |
| Memoria | episódica + semántica con procedencia (sin social completa: solo fiabilidad por agente) |
| Predictor | ensemble 3×GRU-32 |
| Metabolismo | knapsack + bandit, 6 operaciones |
| Curiosidad | VoI simplificado por celda (objeto × acción) |
| Persistencia | SQLite + guardado del mundo |
| Medición | batería de 3 tareas (T1, T2, T3) |

### 2.2 Excluido (y por qué)

| Excluido | Motivo |
|---|---|
| Crecimiento modular (C4) | necesita 100 h para tener señal; el MVP mide la base |
| Sueño/consolidación (C6) | se prueba después; el MVP usa replay en línea |
| Planificación de 3 pasos (C3) | el mundo es de 2 habitaciones; no aporta señal |
| Escuela, tienda, parque, clima | contenido, no mecanismo |
| Habla libre | no es necesario y desvía la evaluación |
| Visuales finales | pixel art mínimo funcional |
| Multijugador, audio, guardado en nube | fuera de alcance |

**Criterio de recorte:** si un elemento no cambia la respuesta a la pregunta del §1, está fuera.

---

## 3. Arquitectura del MVP

```
┌──────────────┐    JSONL/TCP    ┌───────────────────────────────────┐
│ Godot 4.x    │◀───────────────▶│ Python 3.12                       │
│ 1 escena     │                 │ S1 · S2 · M1 · M2 · M3 · P1       │
│ 3 personajes │                 │ C1 · C2 · A1                      │
│ 14 objetos   │                 │ (M4 reducida a 8 habilidades)     │
└──────────────┘                 └───────────────────────────────────┘
```

- Un solo proceso Python, sin multiproceso (simplicidad y medición limpia).
- PyTorch solo para P1 y el codificador; el resto es Python + NumPy.
- `M4` se implementa como tabla de habilidades con precondiciones, no como intérprete DSL completo (se introduce en F3; el MVP usa una versión mínima para no bloquear).

---

## 4. Las tres tareas de medición

### T1 — Denominación (grounding)
El NPC dice “Esto es un {objeto}” mientras el objeto está a la vista. Tras N exposiciones, se evalúa: se presenta el objeto sin nombre y se pide (por acción `look_at` + etiqueta interna) la etiqueta correcta entre 10. Se mide acierto y exposiciones necesarias.

### T2 — Recuerdo episódico
Se guionizan 40 episodios (“la taza estaba en la cocina cuando mamá dijo ‘desayuno’”). Se pregunta por lugar u objeto. Se mide exactitud y calibración.

### T3 — Predicción
En rutina doméstica, se mide top-1 y top-3 del siguiente evento. Baseline: frecuencia de eventos.

Cada tarea tiene 20–40 ensayos, generados automáticamente con semilla.

---

## 5. Condiciones y comparaciones del MVP

| Condición | Descripción |
|---|---|
| M1 | MVP completo |
| M2 | MVP sin memoria semántica (solo episodios) |
| M3 | MVP con metabolismo fijo (sin bandit) |
| M4 | MVP con curiosidad aleatoria |
| B1 | Agente de reglas (tabla) |

Cinco condiciones × 5 semillas = 25 ejecuciones de 10 h virtuales. **[EST]** 25 × 20 min reales ≈ 8,5 h de cómputo, ejecutable en una noche.

**Nota:** 5 semillas es bajo. El MVP busca señal, no confirmación; los resultados se reportan como preliminares y se replican en F7 con 10.

---

## 6. Criterios de aceptación del MVP

| ID | Criterio | Umbral | Si falla |
|---|---|---|---|
| A1 | T1 supera a B1 | ≥ 70 % vs. ≤ 40 % | revisar percepción/grounding |
| A2 | T1 necesita pocas exposiciones | ≤ 20 por objeto | revisar codificador |
| A3 | T2 exactitud | ≥ 55 % | revisar M2/recuperación |
| A4 | T3 supera baseline de frecuencia | +15 puntos top-3 | revisar P1 |
| A5 | M1 > M2 en T2 | ≥ 10 puntos | la semántica no aporta: eliminarla |
| A6 | M1 > M3 en capacidad/MU | ≥ 10 % | el metabolismo no aporta: eliminarlo |
| A7 | M1 > M4 en T1+T3 | ≥ 10 puntos combinados | la curiosidad por VoI no aporta |
| A8 | RAM pico | ≤ 700 MB | recortar |
| A9 | Latencia p95 por ciclo | ≤ 120 ms | optimizar o recortar |
| A10 | Sin fuga de información | AUC ≤ 0,55 | bloqueante |
| A11 | Reproducibilidad | misma semilla ⇒ misma traza | bloqueante |

**A5, A6 y A7 son los criterios que deciden el futuro del proyecto.** Si los tres fallan, la conclusión del MVP es que la hipótesis no se sostiene en su forma actual y debe reformularse.

---

## 7. Presupuesto de recursos del MVP

| Recurso | Límite | Medición |
|---|---|---|
| Parámetros | ≤ 300 k | `sum(p.numel())`, impreso al inicio |
| RAM pico (RSS) | ≤ 700 MB | muestreo cada 100 ms |
| CPU media | ≤ 35 % de un núcleo | `psutil` |
| Latencia p95 | ≤ 120 ms | cronómetro por ciclo |
| Tamaño de `nemo.db` tras 10 h | ≤ 40 MB | `du` |
| Tiempo real por 10 h virtuales | ≤ 25 min | reloj |

Si se incumple, se recorta alcance (menos objetos, menos NPC), **no** se relajan los umbrales.

---

## 8. Plan de construcción del MVP (6 semanas [EST])

| Semana | Entregable | Verificación |
|---|---|---|
| 1 | Mundo de 2 zonas, 14 objetos, 3 personajes, puente TCP | test de conexión y de percepción |
| 2 | S1 + M2 + guardado; E10 | 40 episodios en 30 min virtuales |
| 3 | P1 + S2 + M1 | error < baseline en 70 % de ventanas |
| 4 | M3 con procedencia + T1/T2 | T1 ≥ 60 % |
| 5 | C1 + C2 + T3 | A6 y A7 medidos |
| 6 | 25 ejecuciones + informe | tabla completa con 5 semillas |

**Definición de terminado:** `make mvp` ejecuta las 25 corridas y genera `results/mvp.csv` + `results/mvp.md` con todas las métricas, sin intervención manual.

---

## 9. Contrato mínimo de datos

Se implementa el subconjunto del Documento 2:

- `obs/1` con `visible`, `audible`, `events`, `self`, `clock`.
- `act/1` con `action`, `target`, `params`.
- Tablas `episodes`, `events`, `beliefs`, `belief_sources`, `budget_log`, `introspection`.
- `Belief` con los cinco tipos de procedencia desde el día 1 (aunque M3 se implemente en la semana 4, el esquema existe antes).

**No** se implementan en el MVP: `modules`, `contradictions` (se registran como `DISPUTED` en `beliefs.status`), `skills` normalizadas.

---

## 10. Guion de la demo (5 minutos)

1. El agente despierta en la cocina; la madre dice “la taza roja”.
2. El agente mira, se acerca y coge la taza (T1).
3. Se le pregunta dónde estaba la taza esta mañana; responde con el episodio (T2).
4. Se cambia la rutina (la madre no aparece a la hora habitual); el agente predice mal, muestra sorpresa y luego actualiza (T3).
5. El panel de depuración muestra el presupuesto gastado por operación y el número de parámetros, que no ha cambiado.

La demo **no** se usa como evidencia; sirve para inspección humana y para detectar fallos evidentes.

---

## 11. Riesgos específicos del MVP

| Riesgo | Mitigación |
|---|---|
| El mundo es tan pequeño que todo se aprende de memoria | objetos en posiciones variables; T1 con instancias no vistas |
| El predictor aprende la rutina y parece “comprender” | T3 con eventos fuera de rutina |
| El metabolizador “ahorra” no haciendo nada | métrica capacidad/MU, no MU solo |
| 5 semillas dan falso positivo | reportar IC y replicar en F7 |
| El agente explota el guion | aleatorizar orden y posiciones |

---

## 12. Qué decisiones del MVP se congelan

Para que el MVP sea interpretable, **no** se cambiarán durante las 25 ejecuciones: umbrales de aceptación, pesos de la puntuación, número de semillas, tamaño del predictor, número de objetos. Cualquier cambio reinicia la campaña y se documenta.

---

## 13. Resultado esperado y su interpretación

| Patrón de resultados | Interpretación | Acción |
|---|---|---|
| A1–A7 pasan | la hipótesis es viable a pequeña escala | continuar a F5/F6 del Documento 6 |
| A1–A4 pasan, A5–A7 fallan | el aprendizaje funciona; la memoria estructurada y el metabolismo no aportan | reducir NÉMESIS a “predictor + episodios” y replantear la tesis |
| A1–A4 fallan | el problema es de percepción o de representación, no de arquitectura | volver a F1/F2, no añadir módulos |
| Todo falla | el MVP está mal construido o la hipótesis es falsa | auditar el MVP antes de concluir |

El MVP **no** puede demostrar que la arquitectura sea buena; solo puede demostrar que es viable o que no lo es en su forma actual. Esa es su función.
