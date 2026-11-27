# Documento 4 — Diseño del mundo virtual

**Mundo de referencia: “Barrio de los Álamos”**
Motor: Godot 4.x (MIT). 2D, pixel art, simulación persistente. El mundo es el banco de pruebas, no el producto: su función es generar experiencias **observables y reproducibles**.

---

## 1. Principios del mundo

1. **La lógica manda; el píxel es presentación.** Toda la información que consume el cerebro existe como datos estructurados antes de dibujarse. El render es opcional y desactivable.
2. **El tiempo virtual es independiente del real.** Se puede simular a 1×, 10×, 60× o en modo “turbo sin render” a 600×.
3. **Persistencia total.** Cerrar y reabrir debe restaurar el mismo estado, incluido el clima, las rutinas y las relaciones.
4. **Determinismo con semilla.** Misma semilla + mismas acciones ⇒ mismo mundo. Sin esto no hay experimentos reproducibles.
5. **Percepción limitada y explícita.** El cerebro no puede consultar el estado global; solo recibe lo percibido.
6. **Coste cognitivo de los demás agentes ≈ 0.** Los NPC usan utilidad simple, no LLM.

---

## 2. Arquitectura de simulación

```
┌─────────────────────────────────────────────────────────────┐
│                      PROCESO GODOT                          │
│                                                             │
│  ┌────────────┐   ┌────────────┐   ┌─────────────────────┐  │
│  │ WorldClock │──▶│ Scheduler  │──▶│ EntitySystem        │  │
│  │ fijo 20 Hz │   │ (eventos)  │   │ (personas, objetos) │  │
│  └────────────┘   └────────────┘   └──────────┬──────────┘  │
│        │                                      │             │
│        ▼                                      ▼             │
│  ┌────────────┐   ┌────────────┐   ┌─────────────────────┐  │
│  │ Climate    │   │ SocialGraph│   │ Physics2D (tiles)   │  │
│  └────────────┘   └────────────┘   └─────────────────────┘  │
│                                               │             │
│                              ┌────────────────▼──────────┐  │
│                              │ PerceptionService         │  │
│                              │ FOV · oclusión · audición │  │
│                              └────────────────┬──────────┘  │
│                                               │             │
│         ┌─────────────────────────────────────▼──────────┐  │
│         │ Bridge TCP (JSON Lines, loopback)              │  │
│         └─────────────────────────────────────┬──────────┘  │
└───────────────────────────────────────────────┼─────────────┘
                                                │
                                    ┌───────────▼───────────┐
                                    │  CEREBRO (Python)     │
                                    └───────────────────────┘
```

### 2.1 Bucle de simulación

- **Tick lógico fijo**: 20 Hz (50 ms). Todo el estado avanza en pasos discretos, nunca en `_process(delta)` con tiempo variable.
- **Tick cognitivo**: el cerebro no corre a 20 Hz. Recibe eventos y decide; puede tardar varios ticks del mundo en responder (latencia realista). Mientras tanto, el personaje ejecuta la acción en curso.
- **Aceleración**: en modo turbo se ejecutan N ticks por frame sin render y sin física de presentación; el puente acumula eventos y los entrega en lote.
- **Presupuesto por frame**: el proceso Godot no debe superar el 70 % de un núcleo a 60× **[EST]**.

### 2.2 Determinismo

- RNG único con semilla `world_seed`, derivado por sistema (`rng.clima`, `rng.npc`, `rng.eventos`) para que añadir un sistema no altere a los demás.
- Toda decisión de NPC usa el RNG del sistema, no `randf()` global.
- Registro de acciones con `tick` y `actor`, reproducible hacia atrás (replay de estado, no de píxeles).

---

## 3. Geografía y contenido

### 3.1 Layout (v1)

```
      [parque]        [escuela]         [tienda]
         │               │                 │
   ──────┼───────────────┼─────────────────┼──────  calle principal
         │               │                 │
   [casa A]        [casa B]          [casa C]
   (familia NÉMESIS) (vecinos)        (vecinos)
         │
     [patio]
```

- 1 casa del protagonista con 4 habitaciones (cocina, salón, dormitorio, baño).
- 3 casas de vecinos (una visitable en v1).
- 1 escuela con 2 aulas y patio.
- 1 tienda con mostrador y estanterías.
- 1 parque con 3 zonas (columpios, banco, estanque).
- Calles conectadas, sin coches en v1 (riesgo y coste innecesarios).
- 6 animales: 2 perros, 1 gato, 3 pájaros (reactivos, no conversacionales).

### 3.2 Objetos cotidianos (48 tipos)

Categorías y ejemplos: muebles (silla, mesa, cama, armario), cocina (taza, plato, cuchara, nevera, fogón), higiene (cepillo, jabón, toalla), ropa (abrigo, zapatos), juguetes (pelota, bloques, muñeco), escuela (lápiz, cuaderno, pizarra), tienda (pan, manzana, moneda), exterior (árbol, banco, columpio, cubo, pala).

Cada tipo define: `attrs` (color, tamaño, estado), `affordances` (coger, abrir, usar, comer, beber, leer, sentarse), `precondiciones` y `postcondiciones`. **Las affordances son datos, no código disperso**; el cerebro las descubre observando consecuencias y preguntando.

### 3.3 Clima y ciclo diario

- Día virtual = 24 min reales a 1× (1 min real = 1 h virtual), configurable.
- Estados: despejado, nublado, lluvia, frío. Afectan a rutinas (parque vacío con lluvia) y a elección de ropa.
- Estaciones simplificadas (2: cálida, fría) para no multiplicar contenido.
- Amanecer 7:00, anochecer 20:00; el sueño del protagonista ocurre 21:30–7:00 (salvo excepciones).

---

## 4. Personajes

### 4.1 Ficha

```json
{
  "id": "npc_003",
  "name": "Marta",
  "role": "madre",
  "age": 34,
  "home": "casa_A",
  "traits": {"paciencia": 0.8, "sociabilidad": 0.6, "orden": 0.7},
  "needs": {"energia": 0.9, "hambre": 0.3, "social": 0.4},
  "schedule": ["despertar", "cocina", "trabajo", "compra", "cena", "dormir"],
  "knowledge": ["cocinar", "comprar", "rutina_casa"],
  "relationships": {"nmo_01": {"tipo": "hijo", "afecto": 0.9, "confianza": 0.95}}
}
```

### 4.2 Comportamiento NPC (deliberadamente simple)

Utilidad por acción, recalculada cada 2 s virtuales:

$$
U(a) = w_e \cdot \text{satisfacción}(a) + w_s \cdot \text{social}(a) + w_r \cdot \text{rutina}(a) - w_c \cdot \text{coste}(a)
$$

- `satisfacción`: reducción de déficit (hambre, energía, social).
- `rutina`: coincidencia con el horario (si es hora de comer, cocinar sube).
- `coste`: distancia + tiempo.
- Selección: softmax con temperatura baja (casi determinista) y ruido pequeño para evitar bucles.

Los NPC **no** aprenden ni tienen memoria episódica. Tienen un estado de necesidades, un horario y un grafo social. Esto es suficiente para producir un mundo creíble y barato, y evita dos problemas: coste y explicaciones falsas sobre “inteligencia social” del entorno.

### 4.3 Habla

Sin generación libre. Cada NPC tiene un repertorio de plantillas por contexto:

```
saludo:      "Hola, {nombre}."
informe:     "El {objeto} está en {lugar}."
enseñanza:   "Esto es un {objeto}. Sirve para {acción}."
corrección:  "No, eso es un {objeto}."
pregunta:    "¿Quieres {acción}?"
respuesta:   "Sí." | "No." | "No lo sé."
```

Las plantillas se rellenan con el conocimiento del NPC. Si el NPC no tiene la creencia, responde “No lo sé” y **no inventa**. Esto es crítico: el mundo no debe ser una fuente de verdad perfecta; debe tener ignorancia y error controlados por el experimentador.

### 4.4 Fiabilidad y error

Cada NPC tiene `trust` y `competencia` por dominio. Con probabilidad `p_error` **[EST]** 0,05–0,15 (configurable por experimento), un NPC afirma algo falso. Esto permite estudiar cómo NÉMESIS maneja información contradictoria (E8) sin construir un mentiroso complejo.

---

## 5. Relaciones sociales

Grafo dirigido con aristas tipadas:

| Relación | Simétrica | Atributos |
|---|---|---|
| familia | sí | afecto, autoridad |
| amistad | sí | afecto, frecuencia |
| vecindad | sí | familiaridad |
| alumno–profesor | no | autoridad, competencia |
| cliente–tendero | no | familiaridad |

Actualización: cada interacción modifica `afecto` y `familiaridad` con un delta pequeño y acotado. Sin dinámicas dramáticas en v1 (no romance, no conflicto grave): introducen variables que no podemos medir con rigor todavía.

**Memoria social del protagonista** (M5) es distinta del grafo del mundo: guarda lo que *él* cree sobre cada persona, incluida su fiabilidad observada. El mundo tiene la verdad; el cerebro tiene creencias. Nunca se sincronizan automáticamente.

---

## 6. Tiempo, horarios y acontecimientos

### 6.1 Horario base

| Hora | Protagonista | Adultos | Escuela |
|---|---|---|---|
| 7:00–8:00 | despertar, desayuno | desayuno | — |
| 8:00–12:00 | escuela (L-V) / casa (S-D) | trabajo/tareas | clases |
| 12:00–14:00 | comida | comida | recreo |
| 14:00–17:00 | juego/exploración | trabajo/tareas | clases |
| 17:00–20:00 | parque/casa/visitas | cena, social | — |
| 20:00–21:30 | cena, rutina | rutina | — |
| 21:30–7:00 | sueño (consolidación) | sueño | — |

### 6.2 Acontecimientos

Sistema de eventos con disparadores declarativos:

```yaml
- id: cumpleanos
  when: {day: 12, hour: 18}
  where: casa_A
  participants: [familia_A, vecinos]
  effects: [tarta, regalos, visita]
  novelty: high
- id: lluvia_fuerte
  when: {weather: lluvia, prob: 0.3}
  effects: [parque_vacio, ropa_abrigo]
- id: clase_especial
  when: {weekday: [2,4], hour: 10}
  where: escuela
  effects: [profesor_nuevo, material_nuevo]
```

Los eventos son la principal fuente de **novedad estructurada**. Sin ellos, el mundo se vuelve predecible y la curiosidad se apaga por saturación (que es, en sí, un resultado interesante que E3 debe medir).

---

## 7. Percepción: el contrato más importante

### 7.1 Reglas

- **Visión**: cono de 120°, radio 8 tiles, oclusión por raycast sobre la rejilla. Un objeto detrás de una pared no se ve, aunque el motor lo tenga cargado.
- **Audición**: radio 5 tiles, atenuado por distancia y por paredes (factor 0,5). El texto oído llega con `conf` proporcional a la claridad.
- **Tacto/propiocepción**: solo el propio cuerpo y lo que sostiene.
- **Memoria**: lo no percibido solo puede recuperarse de M2/M3, con su confianza y antigüedad. El cerebro **no** puede consultar la posición actual de un objeto que no ve.
- **Latencia**: la observación llega con 1 tick de retraso; las acciones tardan en ejecutarse según la habilidad.

### 7.2 Qué nunca se envía

Posiciones de entidades fuera de rango, estados internos de NPC (hambre, humor) no expresados, el grafo social global, el clima futuro, la identidad de objetos no vistos, el resultado de acciones aún no ejecutadas. El `ObservationPacket` se construye **solo** con lo que pasa el filtro.

### 7.3 Prueba de fuga de información

Test automatizado obligatorio: un “agente espía” que intenta predecir el estado global desde los paquetes de percepción no debe superar el azar en variables ocultas (posición de objetos no vistos, humor de NPC). Si lo supera, hay fuga y el experimento no es válido.

---

## 8. Comunicación cerebro ↔ mundo

- **Transporte**: TCP loopback, JSON Lines, un mensaje por línea. Sin ZeroMQ ni dependencias con licencias que compliquen la distribución.
- **Sincronización**: el mundo etiqueta cada paquete con `tick`; el cerebro responde con `tick_de_decisión`. El mundo rechaza acciones con `tick` anterior al actual (obsoletas) y lo registra.
- **Reconexión**: si el cerebro cae, el mundo pausa al protagonista en modo “espera” (no lo sustituye por un NPC), guarda el estado y espera. Al reconectar, envía un paquete completo y reanuda.
- **Modo headless**: `godot --headless` sin ventana, para experimentos por lotes. El mismo binario y el mismo código; solo cambia el render.

### 8.1 Acciones disponibles (v1)

`move_to(tile)`, `look_at(entity)`, `take(obj)`, `drop(obj)`, `use(obj)`, `open(obj)`, `close(obj)`, `eat(obj)`, `drink(obj)`, `sit(obj)`, `give(obj, person)`, `greet(person)`, `ask(person, template, slot)`, `say(template, slots)`, `wait(duration)`, `sleep`.

Diecisiete acciones. Cada una con precondiciones verificables y postcondiciones comprobables. Ampliar el repertorio es una decisión experimental, no una ocurrencia.

---

## 9. Interfaz visual

- **Pixel art 2D**, resolución base 320×180 escalada a 1280×720 (vecino más cercano), paleta de 24 colores.
- **Vista cenital** con el protagonista y NPC visibles; sin HUD de datos internos por defecto.
- **Panel de depuración** (tecla F1): estado, objetivo actual, presupuesto metabólico, últimas 5 operaciones, creencias activas. Es una herramienta de investigación, no parte del juego.
- **Panel de experimento** (F2): métricas en vivo (error de predicción, episodios, módulos, uso de CPU/RAM).
- **Indicadores diegéticos mínimos**: icono de emoción sobre el protagonista (opcional, desactivable) para que un observador humano pueda seguir la escena; nunca se usa como dato para el cerebro.

**Desacoplamiento**: el cerebro no recibe ni envía nada por la interfaz. Cerrar la ventana no debe afectar a la simulación headless.

---

## 10. Persistencia y guardado

| Archivo | Contenido | Frecuencia |
|---|---|---|
| `world.save` | entidades, necesidades, relaciones, clima, reloj, semilla | cada 5 min reales / al cerrar |
| `nemo.db` | memoria y estado del cerebro | cada 60 s virtuales |
| `run.jsonl` | trazas de decisión y métricas | append continuo |
| `config.toml` | semilla, velocidades, parámetros del mundo | al iniciar |

Guardado atómico: escribir a `.tmp`, `fsync`, renombrar. Nunca sobrescribir el guardado bueno con uno parcial.

**Reanudación**: se carga `world.save`, se valida el `tick`, se pide al cerebro que cargue `nemo.db` y se le envía un paquete completo. Si el `tick` del cerebro es anterior, se le informa del salto temporal (“dormiste/estuviste ausente N horas”) y se le permite consolidar antes de actuar. Esto es también un mecanismo de estudio: ¿qué hace con un hueco de información?

---

## 11. Coste y rendimiento

| Elemento | Coste [EST] |
|---|---|
| Godot headless, 60×, 40 entidades | 8–15 % de un núcleo |
| Godot con render, 1× | 15–25 % de un núcleo, 200–300 MB |
| 12 NPC con utilidad simple | <2 % de un núcleo |
| Paquetes de percepción | 1–6 KB × 20 Hz = 20–120 KB/s |
| Guardado | <50 ms, cada 5 min |

El render nunca debe ser la causa de que el cerebro “no llegue”: si el presupuesto se agota, se baja la velocidad o se apaga el render, no se recorta la cognición silenciosamente.

---

## 12. Riesgos del mundo

| Riesgo | Consecuencia | Mitigación |
|---|---|---|
| Mundo demasiado simple | techo de desarrollo bajo, resultados triviales | eventos, variantes, error en NPC |
| Mundo demasiado complejo | imposible atribuir mejoras | v1 con 17 acciones y 48 tipos |
| Fuga de información | resultados inválidos | test de espía obligatorio |
| NPC que “parecen” inteligentes | confusión del evaluador | documentar que son utilidad simple |
| Determinismo roto | no reproducible | RNG por sistema, revisión de código |
| Persistencia inconsistente | pérdida de aprendizaje | guardado atómico + validación de tick |
| Antropomorfización del observador | conclusiones falsas | métricas internas, no impresiones |

---

## 13. Lo que este mundo no pretende

No pretende simular una sociedad real, ni psicología humana, ni desarrollo infantil humano. Es un **ambiente controlado con estructura social suficiente** para medir si los mecanismos de memoria, curiosidad, metabolismo y crecimiento producen aprendizaje acumulativo. Cualquier afirmación sobre “comprensión social” se limita a lo que los experimentos del Documento 5 midan.
