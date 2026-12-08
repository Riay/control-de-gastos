# Roadmap

Estado de paridad con la versión 0 (artifact) y lo que sigue. Cada línea es un PR con su versión.

## v0.1.0 — Base

- [x] Motor financiero: estado de tarjeta mensual y semanal, MSI, sincronización con banco, aplazar, mínimo Banxico / % propio, resumen base efectivo, ocurrencias de fijos
- [x] API v1: tarjetas con estado calculado, estados de cuenta, sincronizaciones, movimientos, fijos, deudas, metas, categorías, resumen, cotización de aplazamiento
- [x] PWA: login, resumen, tarjetas, movimientos (alta y baja)
- [x] Importador del respaldo de la versión 0
- [x] Docker Compose con túnel y respaldos; CI/CD con releases automáticos

## v0.2 — Agenda y captura

- [x] Agenda por quincena: fijos, programados y pagos de tarjeta con "Ya pagué", abonar, aplazar, omitir, otro monto, deshacer
- [x] Aplazar pagos de tarjeta con cotización del servidor y cargo automático del costo al pagar
- [x] Formularios en la PWA: tarjetas (ciclo mensual o semanal y plan de pago), estado de cuenta manual, actualizar con mi banco (con cargos en proceso), fijos y programados

## v0.3 — Plan de deudas

- [x] Simulación avalancha contra bola de nieve con los saldos reales de cada tarjeta: fecha en que quedas sin deudas, intereses totales, orden de liquidación y gráfica mes a mes
- [x] Deudas sin fecha (préstamos, tandas, lo que te deben) con abonos y pagos programados
- [x] Aviso de versión nueva al volver a la app y cada hora

## v0.4 — Uso diario

- [x] Modo oscuro (sigue al sistema o se fija con el botón de la barra)
- [x] Pasar un pago de la agenda a deudas sin fecha y regresarlo
- [x] Pagos ligados a fechas que ya no existen en el calendario del fijo se reconocen (ej. nómina con día cambiado)
- [x] Acceso remoto por Cloudflare Tunnel + Access (PIN por correo)
- [x] Demo con datos ficticios que se restaura cada noche, con ligas de invitación que caducan ([guía](operations/demo.md))

## v0.5 — Importación

- [ ] Importar PDF de estados de cuenta y de movimientos (crédito y débito) en el backend, con detección de duplicados y reglas de categoría
- [ ] Alta de categorías desde la PWA

## v0.6 — Metas y convenios

- [ ] Convenios de liquidación
- [ ] Meta España 2027: aportación necesaria por quincena y proyección

## v0.7 — Operación

- [ ] Notificaciones push de fechas límite (Web Push)
- [ ] Modo sin conexión de solo lectura
- [ ] Exportar a Excel

## Ideas

- App de escritorio nativa envolviendo la PWA con Tauri ([ADR-0001](adr/0001-django-react-pwa.md))
- Reglas de categorización automática aprendidas de lo que corriges
