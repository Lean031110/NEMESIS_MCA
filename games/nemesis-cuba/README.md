# NÉMESIS CUBA — Base maestra del proyecto

**Nombre de trabajo:** NÉMESIS CUBA  
**Tipo:** simulador de vida persistente, multijugador masivo y basado en la economía de un mundo inspirado en Cuba.  
**Plataforma objetivo:** navegador web, con diseño mobile-first y cliente adaptable a PC.  
**Rama de documentación:** `game/nemesis-cuba-foundation-2026-12-02`  
**Estado:** fase 0 — visión, investigación y especificación. No hay juego implementado.

## Qué es

NÉMESIS CUBA pretende simular una vida virtual persistente en un país inspirado en la Cuba contemporánea: provincias conectadas, ciudades, barrios, viviendas, empleo, negocios, bancos, presupuesto público, impuestos, transporte, servicios, inversiones y una economía que reacciona a las decisiones de los jugadores.

El mundo seguirá funcionando aunque un jugador cierre sesión. La autoridad del estado del juego estará en el servidor. Las reglas económicas y administrativas se ejecutarán mediante código determinista y auditable; el núcleo del Estado no dependerá de un LLM.

## Lectura obligatoria

1. [AGENT_GUIDE.md](AGENT_GUIDE.md)
2. [MASTER_PROMPT.md](MASTER_PROMPT.md)
3. [docs/01_GAME_VISION_AND_GDD.md](docs/01_GAME_VISION_AND_GDD.md)
4. [docs/02_SYSTEMS_AND_GAMEPLAY.md](docs/02_SYSTEMS_AND_GAMEPLAY.md)
5. [docs/03_TECHNICAL_ARCHITECTURE.md](docs/03_TECHNICAL_ARCHITECTURE.md)
6. [docs/04_ECONOMY_AND_STATE_AI.md](docs/04_ECONOMY_AND_STATE_AI.md)
7. [docs/05_WORLD_MAP_AND_PROVINCES.md](docs/05_WORLD_MAP_AND_PROVINCES.md)
8. [docs/06_ACCOUNTS_SECURITY_PRIVACY.md](docs/06_ACCOUNTS_SECURITY_PRIVACY.md)
9. [docs/07_REAL_TIME_AND_SCHEDULING.md](docs/07_REAL_TIME_AND_SCHEDULING.md)
10. [docs/08_MODULES_AND_ZERO_DOWNTIME.md](docs/08_MODULES_AND_ZERO_DOWNTIME.md)
11. [docs/09_ROADMAP_AND_ACCEPTANCE.md](docs/09_ROADMAP_AND_ACCEPTANCE.md)
12. [docs/10_LEGAL_RESEARCH_AND_GOVERNANCE.md](docs/10_LEGAL_RESEARCH_AND_GOVERNANCE.md)
13. [docs/11_QA_METRICS_AND_ANTIEXPLOIT.md](docs/11_QA_METRICS_AND_ANTIEXPLOIT.md)
14. [docs/12_DOMAIN_MODEL.md](docs/12_DOMAIN_MODEL.md)
15. [docs/DECISION_LOG.md](docs/DECISION_LOG.md)
16. [docs/research/SOURCES.md](docs/research/SOURCES.md)

## Principios no negociables

- **Servidor autoritativo:** el cliente nunca decide saldos, precios finales, propiedad, multas, salarios ni resultados económicos.
- **Economía contable:** cada movimiento de dinero debe cuadrar en un libro mayor de doble partida.
- **Estado auditable:** la IA estatal propone y ejecuta solo políticas dentro de límites publicados, versionados y probados.
- **Mundo persistente:** horarios, trabajos, viajes, negocios y procesos continúan sin que el jugador esté conectado.
- **Cuba verificable:** territorios, instituciones y legislación se documentan con fuentes y fechas; no se inventan datos oficiales.
- **Modularidad real:** cada módulo tiene contrato, pruebas, permisos, dependencias, migración y rollback.
- **Actualizaciones graduales:** no se promete cero interrupciones mágicas; se diseña para activar funcionalidades sin apagar el mundo y desplegar código mediante rolling/blue-green.
- **Primero estabilidad y economía; después volumen de funciones.**
- **Nada de dinero real ni inversión real** en el juego inicial. Toda moneda e instrumento será ficticio y cerrado al mundo del juego.

## Nota de separación con NÉMESIS MCA

Este directorio describe un producto de videojuego. No equivale a implementar ni validar la arquitectura cognitiva experimental de NÉMESIS MCA. El “Estado inteligente” de NÉMESIS CUBA es inicialmente un sistema algorítmico determinista, no una mente artificial consciente ni un LLM. Si en el futuro se integra una arquitectura cognitiva de NÉMESIS MCA, tendrá que hacerse mediante interfaces separadas y sin concederle autoridad directa sobre el libro contable.

## Riesgo de licencia y publicación

El repositorio padre usa PolyForm Strict 1.0.0 para software y reserva derechos sobre la documentación. PolyForm Strict no es una licencia de software libre/permisiva y restringe distribución y obras derivadas. Esta rama sirve para documentación y diseño. **Antes de escribir código del videojuego o planificar una explotación comercial, el propietario debe decidir una licencia adecuada y crear/migrar el producto a un repositorio independiente.** No copiar código o activos externos sin auditar su licencia. Véase [AGENT_GUIDE.md](AGENT_GUIDE.md).

## Primera meta demostrable

Un usuario puede crear una cuenta, escoger provincia de origen, entrar en un mundo persistente, consultar el teléfono de juego, desplazarse por un primer distrito, viajar entre provincias, abrir una cuenta en Némesis Bank, conseguir un empleo básico y observar movimientos contables verificables. Las 15 provincias y el municipio especial deben existir desde el comienzo como territorios seleccionables y conectados, aunque la densidad de edificios y el detalle gráfico se amplíen por etapas.
