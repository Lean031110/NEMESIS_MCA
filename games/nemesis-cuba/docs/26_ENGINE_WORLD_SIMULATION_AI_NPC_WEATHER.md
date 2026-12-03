# 26 — Motor web, simulación, IA interna, NPC y clima

## 1. Selección del motor

La evaluación comparativa completa está en `docs/27_GAME_ENGINE_EVALUATION_2026-12-02.md`.

**Recomendación provisional actual:** Godot 4 como primer candidato por el equilibrio entre editor 2D, Android nativo, herramientas integradas y licencia MIT. Phaser 4 permanece como rival obligatorio por el requisito navegador/PWA; Defold queda como tercer candidato para medir builds y rendimiento ligero. La decisión no es definitiva y no hay benchmark real todavía.

La decisión anterior NC-029 (Phaser principal/Godot comparador) queda supersedida por NC-037. No construir un motor gráfico propio salvo que el benchmark demuestre una limitación bloqueante en los motores existentes.

Punto crítico: Godot 4 web usa WebAssembly y WebGL 2 con renderer Compatibility, y puede rendir peor que el cliente Android nativo. Phaser se ejecuta directamente en navegador, pero requiere integrar o construir más herramientas de edición. Comparar ambos con la misma escena y dispositivos reales; Defold se incluye como tercer control.

## 2. Separación

Motor cliente dibuja y recibe input; servidor autoritativo valida posición, colisiones, inventario, tiempo, contratos, transacciones y resultados; simulador actualiza ciudades/NPC/economía/clima por eventos; IA estatal evalúa indicadores y propone/aplica políticas limitadas; DB guarda eventos/ledger; PWA cachea recursos pero no es autoridad. El cliente envía intención, nunca resultado.

## 3. NPC nacionales por niveles

A: NPC cercanos al jugador: movimiento, colisiones, entradas y animación detallada con límite de entidades.

B: NPC de ciudad: horarios, trabajo, consumo y rutas por eventos/intervalos, sin pathfinding cada frame.

C: población nacional: agregados por ciudad/sector (empleo, demanda, movilidad, stock), scheduler por eventos y lotes. NPC agregado se materializa cuando es relevante. Misma semilla/versión reproduce resultados.

NPC visibles pueden caminar, entrar a edificios, comprar, trabajar y volver a casa. Fuera de cámara se simulan por agenda/estadísticas. No calcular cada habitante del país cada segundo.

## 4. IA estatal

Reglas deterministas, modelos estadísticos simples, optimización con límites, anomalías y simulación de escenarios. No LLM para impuestos, tasas, multas, nóminas o mercado. Cada política tiene inputs/outputs, restricciones, versión, vigencia, explicación, métricas y rollback. No crea CUP sin asiento; no confisca sin regla/evidencia; no multa solo por score; no altera odds por gasto premium. La IA publica eventos de dominio; no controla directamente renderer ni sprites.

## 5. Navegación

Mapa por nodos/tiles transitables; A* o grafo para NPC; cachear rutas y recalcular solo si cambian obstáculos. Red vial separada de peatones. Reservas de puertas/colas para no bloquear accesos. Jitter determinista en horarios. Fallback si NPC queda atrapado, con telemetría y sin teleport visible injustificado.

## 6. Clima oficial

INSMET (https://www.insmet.cu/) es fuente primaria a investigar; no asumir API pública estable ni permiso de reutilización. Adaptador guarda fuente, estación, observación/pronóstico, timestamp, provincia, calidad y TTL. Modos automático (dato oficial fresco), simulado (estacional/determinista) y manual (override con autor, motivo y vigencia). Si vence TTL, no mostrar como tiempo actual; usar simulación etiquetada. Al principio la lluvia afecta ambientación, charcos y rutinas leves, no salud/economía.

## 7. Tiempo y scheduler

UTC interno; presentación America/Havana. Scheduler durable, idempotente, eventos versionados, recuperación tras reinicio, procesamiento por lotes y límites de progreso offline. No tick por personaje cada segundo.

## 8. Rendimiento

Medir FPS/frame-time, memoria, descarga, primera carga, sprites visibles, NPC activos, coste pathfinding, latencia/reconexión y datos. Usar chunks, atlas, batching, culling, pooling, animaciones compartidas, límites de partículas/filtros, snapshots reducidos y caché versionada. Evitar blur global por frame.

## 9. Aceptación

Servidor valida posición/transacciones; políticas reproducibles; NPC no bloquean ni saturan; clima por provincia muestra fuente/fecha/estado; fallback no presenta datos obsoletos; scheduler recupera sin duplicar pagos/recompensas; el benchmark documenta Godot/Phaser/Defold con escena, assets, configuración y hardware idénticos.


## 10. Modelo detallado y remisión canónica

El documento 32 desarrolla la arquitectura de servidor y los tres niveles de NPC. Regla obligatoria: el cliente dibuja y transmite intenciones; el servidor valida el estado y ejecuta las reglas; la población fuera de cámara se simula por eventos/lotes y agregados, nunca por un tick costoso por individuo a cada frame.

La IA estatal se divide en controladores deterministas para economía/tesorería, electricidad, abastecimiento, movilidad, misiones/eventos y supervisión. Un modelo generativo, si se usa, solo propone texto de ambientación filtrado y aprobado; nunca tiene autoridad monetaria, electoral, contractual o sancionadora.

La electricidad se describe en documento 30: generación regional, subestaciones, circuitos por barrio y medidores de hogar. Las fachadas residenciales e interiores privados se describen en el mismo documento. No desarrollar un motor gráfico propio.
