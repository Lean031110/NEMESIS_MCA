# 40 — GitHub, integración continua y web de pruebas automática

Estado al 2026-12-02: investigación documentada; no existe cliente web compilable ni despliegue conectado.

## 1. Estado real del repositorio

Lean031110/NEMESIS_MCA es público, su rama por defecto es main y la rama de NÉMESIS CUBA contiene documentación de diseño. El árbol raíz no contiene package.json, configuración de motor, proyecto web, workflow de despliegue ni aplicación ejecutable. Por tanto todavía no hay artefacto web que publicar.

Antes de escribir código del videojuego se debe resolver la licencia PolyForm Strict del repositorio padre y crear/migrar el código a un repositorio independiente con licencia elegida por el propietario. La web pública y sus previews deben construirse desde ese repositorio del juego, no desde NEMESIS_MCA.

## 2. Recomendación: Cloudflare Pages con Git integration

Para el cliente web estático/PWA, Cloudflare Pages es la opción recomendada para staging gratuito inicial:
- conectar el repositorio independiente mediante la integración oficial de GitHub;
- definir main como rama de producción y ramas/PR de desarrollo como previews;
- cada push a una rama admitida produce build y despliegue;
- cada Pull Request del mismo repositorio obtiene URL de preview que se actualiza con los nuevos commits;
- activar checks de despliegue y revisar el resultado antes de aceptar un PR.

Al 2026-12-02, el plan Free documenta 500 builds/mes, un build concurrente y timeout de 20 minutos. Límite de sitio: 20.000 archivos y 25 MiB por archivo. Verificar de nuevo al crear el proyecto porque los límites pueden cambiar.

Pasos en la futura cuenta:
1. Crear cuenta Cloudflare y abrir Workers & Pages.
2. Create application → Pages (o la ruta que el panel presente como Git-connected static site).
3. Conectar GitHub y autorizar solo el repositorio del juego.
4. Elegir el repositorio de NÉMESIS CUBA independiente.
5. Configurar Framework preset según el cliente real. Para React/Vite, build command típico npm run build y output directory dist; no asumir estos valores si el proyecto usa Godot, Phaser u otra estructura.
6. Production branch = main.
7. Preview branches = ramas de PR/feature/staging seleccionadas; nunca exponer secretos de producción en previews.
8. Definir variables independientes para production, preview y local.
9. Establecer API base URL de staging y CORS permitido.
10. Crear un PR de prueba, verificar la URL de preview y confirmar que un segundo commit actualiza la misma preview.
11. Solo después de revisión, actualizar producción mediante merge autorizado a main.

La instalación requiere acción del propietario en el panel Cloudflare y permisos GitHub; esta documentación no significa que ya esté conectado.

## 3. Qué se despliega y qué no

Pages sirve los archivos estáticos del portal y cliente web. No ejecuta por sí solo el backend persistente del MMO, scheduler, PostgreSQL, economía, simulador ni proceso WebSocket Node de larga duración. Ese backend se despliega aparte en infraestructura compatible y mantiene su propia base de datos y observabilidad.

Para pruebas, un preview web apunta a un backend de staging con datos sintéticos. Nunca apunta a producción por defecto. No insertar claves privadas en variables VITE_ o en el bundle: toda variable del cliente se considera pública.

## 4. GitHub Pages

GitHub Pages puede publicar desde una rama o GitHub Actions y es gratuito para repositorios públicos. Sin embargo, GitHub indica expresamente que Pages no está permitido como alojamiento gratuito para operar un negocio online, comercio electrónico o software como servicio comercial. No es la opción elegida para la futura web del MMO. Puede servir para documentación personal no transaccional, no para el cliente comercial.

## 5. Vercel Hobby

Vercel ofrece integración GitHub y previews automáticas, pero sus términos reservan el plan Hobby para uso personal/no comercial. Como NÉMESIS CUBA tiene intención comercial, no se debe asumir que el plan Hobby es una ruta admisible para staging del producto comercial. Considerar Pro solo cuando el presupuesto lo permita.

## 6. GitHub Actions

Los workflows de CI pueden ejecutar lint, tests, build y análisis en cada PR. GitHub indica que Actions es gratuito para runners estándar en repositorios públicos; repositorios privados usan minutos incluidos del plan. Mantener workflows rápidos y limitar matrices. Cloudflare Git integration puede encargarse del deploy; Actions se usa para pruebas, no duplicar despliegue si no aporta valor.

## 7. Audio y assets grandes

Assets pequeños pueden publicarse junto al cliente. Para archivos de audio grandes o catálogos versionados, evaluar Cloudflare R2/CDN. Su tramo gratuito documentado incluye 10 GB-mes de almacenamiento Standard, 1 millón de operaciones clase A, 10 millones clase B y egress sin cargo; el exceso de almacenamiento/operaciones puede costar. Medir descargas reales y límites de caché.

## 8. Seguridad del staging

- Separar dominio, base de datos, cuentas, secretos, monedas y pagos de producción.
- Utilizar datos sintéticos; nunca copiar PII o movimientos reales.
- Desactivar recargas NEM, donaciones, correo externo y publicidad real por defecto en staging.
- Restringir URLs de preview si el contenido no debe ser público; recordar que previews públicas pueden ser visitables.
- Proteger endpoints con allowlists, tokens temporales y rate limits.
- No compartir logs o variables de entorno en el cliente.
- Definir un botón/flag para apagar el entorno de prueba y borrar datos sintéticos.

## 9. Criterios de aceptación

Un PR de staging debe generar un build correcto, URL de preview, estado visible en GitHub y pruebas E2E básicas. Un nuevo commit al PR debe actualizar el preview. Ninguna prueba escribe en producción. La rama main solo despliega producción tras aprobación.
