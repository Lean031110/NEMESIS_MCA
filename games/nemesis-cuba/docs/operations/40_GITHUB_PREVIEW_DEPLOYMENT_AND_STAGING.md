# 40 — GitHub, CI y web de pruebas automática

**Última comprobación:** 2026-12-02 (America/Havana).  
**Estado:** solución seleccionada para previews; integración de Cloudflare no configurada.  
**Aplicación disponible:** prototipo local React 19 + TypeScript + Vite en games/nemesis-cuba/app/. No hay backend MMO.

## 1. Estado real

- Repositorio actual: Lean031110/NEMESIS_MCA, público, rama por defecto main.
- Rama de diseño/prototipo: game/nemesis-cuba-foundation-2026-12-02; PR #12 está Draft y no fusionado.
- En esta rama existe una aplicación estática Vite: package.json, package-lock.json, React, TypeScript, Canvas y Vitest. Es solo un prototipo local, no una plataforma multijugador.
- En la consulta del commit de PR más reciente, GitHub Actions no devolvió ejecuciones asociadas al evento pull_request. No se encontró evidencia de un workflow CI específico de NÉMESIS CUBA ejecutándose en ese commit.
- No se encontró configuración confirmada de Cloudflare Pages, despliegue preview, backend, PostgreSQL ni endpoint WebSocket.
- El repositorio padre tiene régimen PolyForm Strict y es público. Por NC-067, el producto de producción se migrará a un repositorio privado independiente antes de programar backend, auth real o despliegue.

**No afirmar que existe una web online de pruebas.** Existe código compilable documentado, pero no una URL publicada ni una integración autorizada.

## 2. Selección: Cloudflare Pages Git integration para el frontend

Para el primer staging estático se elige Cloudflare Pages con integración GitHub. La documentación oficial confirma:
- Cada push a una rama habilitada puede disparar build y despliegue automático.
- Las ramas personalizadas pueden obtener previews sin afectar el despliegue de producción.
- Los Pull Requests del mismo repositorio conectado reciben una URL de preview que se actualiza con los nuevos commits.
- GitHub recibe status checks del build/deployment.

Fuentes oficiales verificadas el 2026-12-02:
- Git integration: https://developers.cloudflare.com/pages/configuration/git-integration/
- GitHub integration: https://developers.cloudflare.com/pages/configuration/git-integration/github-integration/
- Preview deployments: https://developers.cloudflare.com/pages/configuration/preview-deployments/
- Limits: https://developers.cloudflare.com/pages/platform/limits/

La documentación de Cloudflare actualmente recomienda Workers Builds para aplicaciones nuevas conectadas a Git. Pages sigue ofreciendo el flujo directo y sencillo de preview requerido para este frontend estático. Se adopta Pages para la primera etapa por simplicidad; si se necesitan funciones serverless o una aplicación full-stack del proveedor, se reevalúa Workers Builds sin migrar el backend del juego a funciones efímeras.

## 3. Configuración recomendada del proyecto de preview

Solo después de crear Lean031110/NEMESIS_CUBA privado y de que el propietario autorice Cloudflare GitHub App:

1. Abrir Cloudflare Dashboard → Workers & Pages → Create application → Pages / Import an existing Git repository.
2. Autorizar acceso únicamente al repositorio privado del juego; no conceder acceso global innecesario.
3. Seleccionar Lean031110/NEMESIS_CUBA.
4. En la primera migración, configurar el directorio raíz de frontend según el monorepo final, previsto como apps/web. No conservar automáticamente la ruta provisional games/nemesis-cuba/app si los archivos fueron migrados.
5. Build command esperado para la app Vite: npm ci && npm run build.
6. Build output directory: dist.
7. Production branch: main. No usar una rama experimental como producción.
8. Preview branches: permitir PRs y ramas feature/* o staging/* deseadas.
9. Configurar API_BASE_URL de staging como variable pública solo si contiene una URL pública, nunca un secreto. Las claves privadas viven exclusivamente en backend.
10. Configurar CORS del backend de staging para los dominios de preview aprobados.
11. Crear un PR de prueba; comprobar URL, status check, build y visualización.
12. Subir un segundo commit a ese PR; confirmar que la preview de rama se actualizó.
13. Abrir la URL desde Android y escritorio; comprobar rutas SPA, recursos, caché y errores.
14. Mantener datos sintéticos y una base aislada por entorno.
15. La rama main solo se actualiza con merge revisado; no se publica producción como efecto accidental de pruebas.

Los PRs creados desde forks pueden no recibir la misma preview automática que los originados en el propio repositorio. No exponer secrets a PRs no confiables. La integración requiere autorización del titular en Cloudflare/GitHub y no puede activarse desde este documento.

## 4. Límites del plan Free consultados

La documentación oficial consultada el 2026-11-28 registra para Cloudflare Pages Free:
- 500 builds al mes.
- Un build simultáneo.
- Timeout por build de 20 minutos.
- Hasta 20.000 archivos por sitio.
- Tamaño máximo de 25 MiB por archivo.
- Retención habitual de previews de 30 días, salvo los 100 deployments más recientes y el deployment de producción actual.

Los límites cambian; volver a comprobarlos en el momento de configuración. La preview del frontend no incluye servidor, scheduler, PostgreSQL ni WebSocket persistente.

## 5. GitHub Actions para CI

Configurar GitHub Actions en el repositorio privado, no confiar solo en el build de Pages. En cada PR ejecutar:
1. instalación reproducible usando lockfile;
2. format check y lint;
3. TypeScript strict typecheck;
4. unit tests;
5. contract/schema tests;
6. integration tests con PostgreSQL efímero;
7. migraciones desde base vacía y desde versión anterior;
8. pruebas de seguridad/dependencias y secret scanning;
9. build del frontend, API y worker;
10. E2E Playwright para flujos esenciales.

No activar deploy de backend a producción desde cualquier push. Preview web solo usa datos sintéticos. Se puede dejar el deployment status como check obligatorio del PR.

GitHub informa que los runners estándar de Actions son gratuitos para repositorios públicos y que los repositorios privados reciben minutos/almacenamiento incluidos según el plan; revisar el consumo real de la cuenta. Fuente: https://docs.github.com/en/actions/concepts/billing-and-usage

## 6. Por qué no GitHub Pages ni hosting gratuito aleatorio para el MMO

GitHub Pages está pensado para páginas estáticas de proyecto y no para operar un negocio online, e-commerce o SaaS comercial; no es el hosting del juego. Fuente oficial: https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features#github-pages

La aplicación del juego necesita backend autoritativo, DB persistente, scheduler durable, WebSocket, backups, monitoreo y protección de secretos. Una página estática gratuita no cumple esos requisitos. No confiar la economía al almacenamiento local o a funciones client-side.

## 7. Separación de entornos

| Entorno | Propósito | Datos | Secreto/credencial |
|---|---|---|---|
| Local | Desarrollo | Fixtures sintéticos | .env local ignorado por Git |
| Preview PR | Revisar UI | Datos sintéticos temporales | Configuración preview, sin credenciales reales |
| Staging API/DB | Integración realista | Datos sintéticos | Secretos únicos de staging |
| Producción | Juego en vivo | Datos reales de juego | Secretos de producción, acceso restringido |

No copiar perfiles, correos, conversaciones, saldos ni compras reales a staging. Toda base de prueba debe poder resetearse.

## 8. Backend, radio y archivos

El backend del juego se alojará aparte de Pages, inicialmente en VPS/entorno Node.js gestionado por el propietario. PostgreSQL, worker y WebSocket se despliegan como servicios persistentes. Se empieza con un único monolito modular y se mide carga/coste antes de escalar.

Los assets ligeros pueden servirse desde Pages/CDN; audio largo y archivos grandes se sirven desde almacenamiento/CDN autorizado (por ejemplo R2 después de medir cuota y coste). El backend solo entrega catálogo/URL firmada/metadatos de radio; no retransmite el stream individual a cada jugador.

No se decide un proveedor de VPS ni se contrata infraestructura sin presupuesto y benchmark de concurrencia.

## 9. Criterios de aceptación

Staging queda verificado cuando:
- un PR de la rama permitida genera URL preview;
- un commit posterior actualiza esa preview;
- los checks son visibles en GitHub;
- build, tests y E2E pasan;
- frontend usa API y datos de staging, no producción;
- no hay secrets en bundle, source maps públicos ni logs de navegador;
- las rutas directas de la SPA funcionan;
- la preview se prueba en móvil y escritorio;
- el backend no queda expuesto sin autenticación, CORS y rate limits;
- un rollback/restauración de preview se puede reproducir.

Hasta completar todos los puntos, el estado es SPECIFIED o IN_PROGRESS, nunca VERIFIED.

## 10. Referencias de proveedor y estado

Cloudflare Pages Free es suficiente para automatizar builds y compartir previews del frontend en etapa temprana, no para operar gratis e ilimitadamente un MMO. GitHub Actions complementa CI; Pages no sustituye una API persistente. Ningún proveedor queda conectado por la investigación.
