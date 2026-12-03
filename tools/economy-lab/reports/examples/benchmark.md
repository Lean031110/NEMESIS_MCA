# Informe de rendimiento

Los tamaños son objetivos de ensayo TEST_ONLY y no representan concurrencia real del videojuego.

| Agentes | Días | Tiempo | µs/agente-día | Agente-días/s | Entradas de libro | Heap Δ | Conciliación |
|---|---|---|---|---|---|---|---|
| 1000 | 5 | 0.32 s | 63.20 | 15822 | 2486 | 3.6 MB | sí |
| 10000 | 5 | 0.47 s | 9.32 | 107289 | 2531 | 5.8 MB | sí |
| 100000 | 5 | 2.26 s | 4.52 | 221140 | 2469 | 15.6 MB | sí |

La memoria se mide como delta de heap antes/después y es una aproximación; no incluye memoria nativa del runtime.

