# Registro de decisiones — NÉMESIS CUBA

Las decisiones provisionales no se convierten en definitivas hasta que exista evidencia y aprobación cuando corresponda.

| ID | Fecha | Decisión / hipótesis | Estado | Motivo / siguiente paso |
|---|---|---|---|---|
| NC-001 | 2026-12-02 | Mantener NÉMESIS CUBA en un directorio y rama separados dentro de NEMESIS_MCA durante la fase de documentación | Aprobada para documentación | No mezclarlo con el código ni las hipótesis de NÉMESIS MCA |
| NC-002 | 2026-12-02 | Antes de implementar el videojuego, resolver la licencia y crear/migrar a un repositorio independiente | Obligatoria / pendiente de ejecución | El repo padre usa PolyForm Strict para software; no equivale a licencia comercial/permisiva |
| NC-003 | 2026-12-02 | Mundo nacional compartido con 15 provincias y municipio especial | Provisional | Verificar lista completa de municipios y datos primarios |
| NC-004 | 2026-12-02 | Plataforma inicial navegador, mobile-first | Provisional | Comparar stack, coste y rendimiento móvil |
| NC-005 | 2026-12-02 | Motor propio de reglas/economía; reutilizar bibliotecas maduras de infraestructura | Aprobada como principio | Reduce riesgo sin renunciar a sistemas de juego originales |
| NC-006 | 2026-12-02 | Estado inteligente inicial determinista y no basado en LLM | Aprobada como principio | Auditoría y reproducción de decisiones |
| NC-007 | 2026-12-02 | Separar Banco Central Némesis y Tesorería estatal | Aprobada como principio | Claridad contable y fiscal |
| NC-008 | 2026-12-02 | Hora de juego 1:1 y presentación con America/Havana | Provisional, propietaria solicitada | Resolver descanso comprimido sin acelerar el reloj global |
| NC-009 | 2026-12-02 | Módulos con contratos versionados, flags, migrations expand/contract y rolling deploy | Aprobada como objetivo | No prometer cero downtime con una sola instancia |
| NC-010 | 2026-12-02 | Primera fase no incorpora chat por provincia | Aprobada por alcance | Diseñar contratos y añadir después de seguridad/moderación |
| NC-011 | 2026-12-02 | Los activos de inversión iniciales son ficticios y no se conectan a dinero real | Aprobada como salvaguarda | Evitar exposición financiera/regulatoria y fraude |
| NC-012 | 2026-12-02 | El username es el identificador público; nombre completo/teléfono se mantienen privados | Aprobada | Datos personales solo con finalidad y acceso restringido |
| NC-013 | 2026-12-02 | La presentación del mundo será 2D; la proyección/cámara concreta se decidirá mediante prototipo y benchmark | Aprobada | No desarrollar renderizado 3D; comparar cenital y oblicua/isométrica 2D sin cambiar la decisión de usar 2D |
| NC-014 | 2026-12-02 | La siesta dura 30 segundos reales, recupera energía parcialmente y no adelanta el reloj mundial | Aprobada | Mecánica personal limitada; definir magnitud, enfriamiento y límites mediante balanceo y pruebas |
| NC-015 | 2026-12-02 | Username y correo son obligatorios; nombre completo y teléfono son privados y solo se recopilan si existe necesidad justificada | Aprobada | Aplicar minimización, finalidad, consentimiento/base legal y acceso restringido; no exigir datos innecesarios |

## Decisiones que debe tomar el propietario

1. Proyección/cámara concreta dentro de 2D: cenital u oblicua/isométrica 2D; decidir con prototipo y benchmark.
2. Edad mínima de cuenta y política de menores.
3. Nombre institucional final del banco: “Banco Central Némesis” / marca “Némesis Bank”.
4. Si habrá más de un personaje por cuenta.
5. Monetización futura, si existe, sin ventajas pay-to-win.
6. Presupuesto mensual máximo y objetivo de concurrencia.
7. Licencia del nuevo repositorio y política de contribuciones.
8. Nivel de fidelidad geográfica: mapa navegable completo vs distritos detallados de forma progresiva.
9. Parámetros de balanceo de la siesta: recuperación exacta, enfriamiento y límites antiabuso.
