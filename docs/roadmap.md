# Roadmap

Estado de paridad con la versión 0 (artifact) y lo que sigue. Cada línea es un PR con su versión.

## v0.1.0 — Base (este release)

- [x] Motor financiero: estado de tarjeta mensual y semanal, MSI, sincronización con banco, aplazar, mínimo Banxico / % propio, resumen base efectivo, ocurrencias de fijos
- [x] API v1: tarjetas con estado calculado, estados de cuenta, sincronizaciones, movimientos, fijos, deudas, metas, categorías, resumen, cotización de aplazamiento
- [x] PWA: login, resumen, tarjetas, movimientos (alta y baja)
- [x] Importador del respaldo de la versión 0
- [x] Docker Compose con túnel y respaldos; CI/CD con releases automáticos

## v0.2 — Agenda y captura

- [ ] Agenda por quincena: fijos, programados y pagos de tarjeta con "Ya pagué", abonar, aplazar
- [ ] Formularios en la PWA: tarjetas, estado de cuenta manual, actualizar con mi banco, plan de pago
- [ ] Importar PDF de estados de cuenta y movimientos (crédito y débito) en el backend

## v0.3 — Deudas y metas

- [ ] Plan de deudas (avalancha / bola de nieve) con simulación
- [ ] Convenios de liquidación
- [ ] Meta España 2027: aportación necesaria por quincena y proyección

## v0.4 — Operación

- [ ] Notificaciones push de fechas límite (Web Push)
- [ ] Modo sin conexión de solo lectura
- [ ] Exportar a Excel

## Ideas

- App de escritorio nativa envolviendo la PWA con Tauri ([ADR-0001](adr/0001-django-react-pwa.md))
- Reglas de categorización automática aprendidas de lo que corriges
