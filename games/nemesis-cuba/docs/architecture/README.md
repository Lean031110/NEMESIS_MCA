# Arquitectura y simulación

Fuentes canónicas: `../03_TECHNICAL_ARCHITECTURE.md`, `../08_MODULES_AND_ZERO_DOWNTIME.md`, `../12_DOMAIN_MODEL.md`, `../26_ENGINE_WORLD_SIMULATION_AI_NPC_WEATHER.md`, `../27_GAME_ENGINE_EVALUATION_2026-12-02.md`, `../32_SERVER_AI_NPC_AND_PERFORMANCE_MODEL_2026-12-02.md` y `45_MODULE_CONTRACT_TEMPLATE_AND_INTEGRATION_RULES.md`.

El cliente dibuja y manda intenciones; el servidor conserva la autoridad y el procesamiento del mundo. La IA estatal es determinista/auditable; NPC cercanos se detallan y población fuera de cámara se simula por eventos/agregados. Godot es candidato preferido, no motor final hasta benchmark.
