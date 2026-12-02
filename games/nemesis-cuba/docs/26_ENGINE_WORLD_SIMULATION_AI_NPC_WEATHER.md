# 26 — Motor web, simulación, IA interna, NPC y clima

## 1. Motor candidato
**Phaser 4 + TypeScript** es el candidato principal para benchmark web/PWA. Phaser está diseñado para HTML5 y navegadores móviles/escritorio, con WebGL y Canvas. Phaser 4.0 se publicó el 10 de abril de 2026 con renderer WebGL reestructurado y Render Nodes. Fuentes: https://phaser.io/oss/docs/phaser/getting-started/what-is-phaser ; https://github.com/phaserjs/phaser/releases ; https://github.com/phaserjs/phaser/blob/master/changelog/v4/4.0/CHANGELOG-v4.0.0.md

Godot 4 queda como alternativa si se prioriza editor integrado o cliente nativo. En web requiere WebAssembly/WebGL 2, renderer Compatibility y tiene limitaciones móviles; threads pueden exigir cross-origin isolation. C# no exporta a web con Godot 4. Fuente: https://docs.godotengine.org/en/latest/tutorials/export/exporting_for_web.html

No declarar ganador hasta benchmark en Android de gama baja con mapa, NPC y UI reales.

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
Servidor valida posición/transacciones; políticas reproducibles; NPC no bloquean ni saturan; clima por provincia muestra fuente/fecha/estado; fallback no presenta datos obsoletos; scheduler recupera sin duplicar pagos/recompensas; Phaser/Godot se comparan en el mismo móvil/escena.