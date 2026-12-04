# Registro de decisiones de arquitectura (ADR)

Cada decisión que cuesta revertir se documenta aquí con su contexto y consecuencias. Formato: [MADR](https://adr.github.io/madr/) simplificado. Una decisión no se edita: se reemplaza con un ADR nuevo que la marque como sustituida.

| # | Decisión | Estado |
|---|---|---|
| [0001](0001-django-react-pwa.md) | Django/DRF + React PWA en lugar de Rust o app nativa | Aceptada |
| [0002](0002-motor-financiero-puro.md) | Reglas de dinero en un paquete Python puro (`finanzas_core`) | Aceptada |
| [0003](0003-instancia-de-un-usuario.md) | Instancia de un solo usuario, sin multi-tenencia | Aceptada |
| [0004](0004-sesion-mismo-origen.md) | Sesión + CSRF con SPA en el mismo origen, sin JWT | Aceptada |
| [0005](0005-servidor-propio-cloudflare-tunnel.md) | Servidor propio con Docker Compose y Cloudflare Tunnel | Aceptada |
| [0006](0006-sin-integracion-bancaria.md) | Sin conexión directa a bancos | Aceptada |
| [0007](0007-versionado-release-please.md) | SemVer automático con Conventional Commits y release-please | Aceptada |

Plantilla: [template.md](template.md)
