# 0004. Sesión + CSRF con SPA en el mismo origen, sin JWT

- Estado: aceptada
- Fecha: 2026-12-04

## Contexto

El SPA y la API pueden servirse desde el mismo dominio (Nginx reenvía `/api`).

## Decisión

Autenticación por sesión de Django: cookie `HttpOnly`, `Secure` y `SameSite=Lax`, más token CSRF en cada petición que modifica datos. Login con límite de intentos por IP.

## Consecuencias

- Positivas: el token nunca es accesible desde JavaScript (mitiga XSS); revocación inmediata al cerrar sesión; sin manejo de refresh tokens.
- Negativas: el frontend debe estar en el mismo origen que la API. En desarrollo lo resuelve el proxy de Vite.
- Revisión: si aparece un cliente nativo o un tercero consume la API, agregar tokens solo para ese cliente.
