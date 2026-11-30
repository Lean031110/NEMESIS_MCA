# NÉMESIS MCA — presupuesto de cómputo y política de recursos gratuitos

**Estado:** política de diseño; los presupuestos son objetivos iniciales y deben medirse.  
**Objetivo:** desarrollar y validar en hardware convencional, sin convertir una GPU remota ni un servicio pago en requisito del proyecto.

## 1. Política de hardware

- CPU-only es el baseline obligatorio.
- GPU es un acelerador opcional. Solo se activa si una prueba equivalente demuestra menor tiempo total o mejor capacidad por coste, incluyendo transferencia CPU↔GPU y consumo.
- El renderer se puede apagar durante experimentos.
- El mundo debe tener modo headless y tiempo virtual acelerado.
- El host debe imponer topes de RAM, CPU/tiempo, tamaño de memoria persistente y concurrencia.
- No se usa entrenamiento remoto como sustituto de un diseño reproducible.

### Perfil de desarrollo

| Perfil | Objetivo inicial | Uso |
|---|---|---|
| Mínimo | 4 núcleos, 8 GB RAM, 20 GB libres | pruebas funcionales y validación compacta CPU-only |
| Preferido | 4–8 núcleos, 16 GB RAM, SSD/NVMe | desarrollo, campañas cortas y escenarios de mayor tamaño |
| GPU opcional | GPU modesta, si existe | comparación de lotes y operaciones paralelizables |

Estos perfiles proceden del Documento 6 y son objetivos de diseño, no límites ya medidos para el nuevo formato de artefacto.

## 2. Jerarquía de memoria

**CPU cache/registers:** los registros y las cachés L1/L2/L3 son gestionados por el procesador y el sistema; NÉMESIS no decide arbitrariamente qué memoria física colocar ahí. El software debe favorecer localidad y reutilización.

**RAM:** contiene el estado de ejecución, contexto activo, memoria de trabajo, índices calientes y pesos de módulos que se ejecutan en ese momento.

**NVMe:** conserva recuerdos persistentes, episodios, conceptos, índices, checkpoints, logs y pesos de módulos dormidos. Se consultan mediante índices y lotes pequeños controlados.

**HDD/archivo:** respaldo, trazas antiguas y snapshots fríos.

Reglas:
- No reemplazar la RAM por lecturas aleatorias continuas del NVMe.
- Mantener en RAM el módulo actualmente activo y su estado necesario.
- Cargar bajo demanda el módulo dormido y descargarlo solo cuando no tenga trabajo pendiente y su estado esté guardado.
- Recuperar recuerdos por índice; no recorrer la base completa.
- Cachear los recuerdos frecuentes, medir hit rate, bytes leídos y latencia p95.
- La compresión se valida por retención y exactitud de recuperación.
- Usar escrituras atómicas, checksums y migraciones de schema.
- Separar memoria del agente de checkpoints y logs experimentales.

## 3. Métricas obligatorias

Cada ejecución debe registrar:
- CPU total y por proceso (tiempo de CPU y % normalizado por núcleos);
- RAM/RSS pico y promedio;
- latencia de módulo y del ciclo (p50, p95, p99);
- lecturas/escrituras NVMe, bytes y latencia de recuperación;
- tamaño de base de recuerdos, checkpoint y artefacto .nca;
- uso de GPU/VRAM y tiempo de transferencia si aplica;
- throughput de tareas y capacidad alcanzada;
- energía solo cuando exista medidor o telemetría fiable; no inferirla solo desde CPU%.

La métrica central no es “menos RAM” aislada. Es **capacidad medida por coste total**, acompañada de métricas por separado para descubrir compromisos.

## 4. Uso de GitHub Actions

El repositorio es público. La documentación oficial de GitHub indica que los runners estándar hospedados por GitHub son gratuitos para repositorios públicos; los repositorios privados tienen cuotas incluidas según el plan. Fuente: https://docs.github.com/en/actions/concepts/billing-and-usage (consultada 2026-11-30).

Uso previsto:
- pull requests: lint, formato, pruebas unitarias y de contrato;
- pruebas deterministas de percepción y mundo headless;
- smoke tests CPU pequeños;
- benchmarks compactos con límites de tiempo;
- comprobación de schemas, manifiestos y hashes;
- generación de informes resumidos como artefactos de ejecución.

No usar Actions como:
- servidor 24/7;
- sustituto de un laboratorio GPU;
- ejecución de campañas largas no acotadas en cada push;
- almacenamiento permanente de checkpoints grandes;
- lugar para colocar tokens o memorias privadas en logs.

Mantener workflows separados:
1. fast-check: obligatorio en cada PR y corto;
2. experiment-smoke: manual o programado, pocas semillas;
3. full-experiment: manual, acotado y con presupuesto declarado;
4. release-artifact: cuando exista runtime aprobado y pruebas completas.

No se crean workflows hasta la autorización de implementación. La existencia de minutos gratuitos no elimina límites de duración, concurrencia, almacenamiento, uso aceptable ni disponibilidad.

## 5. Uso de Hugging Face

Hugging Face puede servir para:
- versionar datasets pequeños y públicos;
- alojar artefactos de experimento y checkpoints no privados;
- publicar una demostración estática del Observer;
- solicitar un grant comunitario si existe una justificación reproducible;
- realizar pruebas GPU muy puntuales cuando la cuenta y cuota lo permitan.

**No tratar Spaces como una GPU gratuita permanente.** La documentación oficial lista CPU Basic como 2 vCPU, 16 GB RAM y 50 GB de disco, pero aclara que los nuevos Spaces que ejecutan Gradio o Docker requieren un plan de pago; los Static Spaces son gratuitos, pero no ejecutan un backend de cómputo. Fuentes: https://huggingface.co/docs/hub/spaces-overview y https://huggingface.co/pricing (consultadas 2026-11-30).

ZeroGPU ofrece GPU dinámica compartida con cuota limitada. La documentación consultada indica una cuota diaria incluida de 5 minutos para cuentas Free, sujeta a prioridad y reglas del servicio: https://huggingface.co/docs/hub/spaces-zerogpu (consultada 2026-11-30). Es adecuada para pruebas breves y oportunistas, no para entrenamiento prolongado ni para una dependencia central.

La cuota y elegibilidad pueden cambiar; antes de cada campaña se comprueba la documentación y el estado real de la cuenta. No se inicia un recurso que pueda generar cargos sin autorización explícita del propietario.

## 6. Estrategia gratuita recomendada

1. GitHub Actions público como primera línea de CI.
2. Ejecuciones locales reproducibles cuando haya hardware disponible.
3. Hugging Face Hub para conjuntos de datos y artefactos pequeños versionados.
4. Hugging Face Static Space para documentación/visualización estática si resulta útil.
5. ZeroGPU solo para pruebas cortas cuando la cuota real lo permita.
6. Comunidad/grants como opción eventual, nunca como supuesto de planificación.
7. Guardar en Git únicamente código, documentación, configuraciones y fixtures pequeños. Los resultados grandes se referencian por hash y ubicación.

## 7. Criterios de seguridad operativa

- Los workflows no reciben secretos que no necesiten.
- Los artefactos publicados no contienen recuerdos privados ni datos de usuario.
- Los experimentos tienen timeout, tamaño máximo y número de semillas limitado.
- El coste de logging se mide; el modo Observer no se utiliza durante benchmarks oficiales si altera el coste.
- Cada resultado remoto conserva commit, configuración, hardware reportado, fecha y limitaciones.
- Si el servicio gratuito falla o cambia la cuota, el experimento debe poder reintentarse localmente o quedar pausado sin corromper el dataset.
