# Resultados iniciales — Patio Vision Lab F0.1

**Fecha:** 2026-12-01  
**Rama:** `research/patio-vision-lab`
**Estado:** infraestructura F0.1 corregida y validada experimentalmente; no es validación de percepción general.

## Comandos reproducibles

```bash
python3 -m unittest discover -s labs/patio-vision/tests -v
python3 labs/patio-vision/benchmark.py --campaign pilot --seeds 7,11,19 --frames 5 --out /tmp/patio-f01-pilot
python3 labs/patio-vision/benchmark.py --campaign f01 --seeds 101,211,307,401,503,601 --out /tmp/patio-f01-diverse
```

La suite contiene 17 pruebas. Cubre determinismo, replay, observación RGB, hash real, rutas absolutas y traversal, contratos inválidos, bytes en memoria, renderer pixel-level, paredes, cajas opacas, oclusión parcial, auto-oclusión, FOV, alcance, orientaciones, transparencia, superposición, colores compartidos, IDs intercambiables, matching global y separación de recursos.

## Campaña histórica piloto

La campaña de 3 seeds y 5 frames se conserva como piloto histórico. Después de corregir visibilidad y cajas visibles, obtuvo precision mediana `0.5`, recall mediano `0.5`, IoU mediano `1.0`, p95 de render mediano aproximadamente `0.002789 s`, p95 de percepción aproximadamente `0.003252 s` y RSS mediana `19,415,040 bytes`. Estos datos no tienen muestras suficientes para caracterizar un p95 estable.

## Campaña F0.1 ampliada

La campaña ejecutada el 2026-12-01 tuvo 30 episodios independientes, 100 frames medidos por episodio y 10 frames de warm-up separados. Usó `patio-scenario/0.1`, seis seeds base con derivación por episodio, cuatro variantes de layout, seis composiciones y acciones variables.

Resultados agregados por episodio:

- Precision mediana: `0.5`.
- Recall mediano: `0.2`.
- IoU mediano: `1.0`.
- p95 de render mediano: `0.002643 s`.
- p95 de percepción mediano: `0.003266 s`.
- Render-FPS mediano: `401.90`.
- Pipeline-FPS mediano: `176.31`.
- RSS mediana: `22,216,704 bytes`.
- CPU de render mediana: `0.248842 s`.
- CPU de percepción mediana: `0.318793 s`.
- Evaluator mediano: `0.012993 s`.

El benchmark conserva CPU de render, CPU de percepción, tiempo del evaluator, wall time, tamaño de observación y resultados por episodio. El evaluator permanece fuera del coste de percepción.

## Hallazgos positivos y negativos

El renderer ya impide que colores de objetos detrás de una pared o caja opaca aparezcan en escenas de referencia. Las máscaras son por entidad completa, el alpha transparente se mezcla de forma determinista, y el objetivo no se considera su propio oclusor. Baseline 0 procesa bytes recuperados por el sensor y rechaza hash incorrecto, PPM corrupto, contrato inválido y rutas inseguras.

El resultado negativo es esencial: la cobertura cae en escenarios diversos y movimientos; el baseline no identifica clases semánticas, puede fusionar regiones conectadas del mismo color y no implementa tracking, fragmentación ni ID switches. El matching global y el IoU no convierten una región en una clasificación.

La separación `sensor/` y `private/` organiza el experimento, pero no es un sandbox de seguridad contra código arbitrario. Un proceso con permisos puede leer archivos privados. La evaluación sellada todavía no se declara: las semillas y composiciones de esta campaña son conocidas y se usan sólo como evidencia de desarrollo/validación.

## Interpretación

Estos resultados demuestran una infraestructura CPU-first y offline-first con límites auditados. No demuestran que NÉMESIS vea, reconozca, comprenda o posea una arquitectura cognitiva validada. Continúan fuera de alcance CNN, MobileNet, Transformers, MobileViT, Slot Attention, memoria, aprendizaje, decisiones, metabolismo e integración cognitiva.
