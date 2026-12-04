# Seguridad

Datos financieros personales: la regla es exponer lo mínimo.

## Controles

| Riesgo | Control |
|---|---|
| Acceso no autorizado | Sesión de Django con contraseña de 12 caracteres o más; límite de 10 intentos de login por hora por IP; Cloudflare Access opcional como segundo factor |
| Robo de sesión / XSS | Cookie de sesión `HttpOnly` + `Secure` + `SameSite=Lax`; CSP sin scripts externos ni inline; React escapa todo el contenido |
| CSRF | Token CSRF obligatorio en cada petición que modifica datos; `CSRF_TRUSTED_ORIGINS` limitado al dominio público |
| Clickjacking | `X-Frame-Options: DENY` y `frame-ancestors 'none'` |
| Exposición de red | Sin puertos abiertos: el acceso entra por un túnel saliente. `db` y `api` solo viven en la red interna de Docker |
| Secretos | Solo en `deploy/.env` (ignorado por git). Producción no arranca si `DJANGO_SECRET_KEY` mide menos de 40 caracteres |
| Inyección SQL | Solo ORM de Django y consultas parametrizadas |
| Dependencias | Dependabot semanal; versiones fijadas en `requirements.txt` y `package-lock.json` |
| Pérdida de datos | Respaldo diario + respaldo previo a cada actualización; migraciones dentro de transacción |
| Credenciales bancarias | Nunca se piden ni se guardan ([ADR-0006](docs/adr/0006-sin-integracion-bancaria.md)) |
| Contenedores | API corre con usuario sin privilegios (uid 10001); imágenes base oficiales slim/alpine |

## Reportar un problema

Abre un *security advisory* privado en GitHub (Security → Report a vulnerability). No abras un issue público.
