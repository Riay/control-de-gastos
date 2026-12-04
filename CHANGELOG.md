# Changelog

Este archivo lo mantiene [release-please](https://github.com/googleapis/release-please) a partir de los commits. Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [SemVer](https://semver.org/lang/es/).

## 0.1.0 (2026-12-04)

### Funciones nuevas

* Motor financiero `finanzas_core`: estado de tarjeta (ciclo mensual y semanal), mínimo Banxico o % propio, MSI, sincronización con banco, costo de aplazar, resumen base efectivo y ocurrencias de fijos.
* API v1 con sesión + CSRF: tarjetas con estado calculado, estados de cuenta, sincronizaciones, movimientos, fijos, deudas, metas, categorías, resumen mensual y cotización de aplazamiento.
* PWA instalable: inicio de sesión, resumen del mes, tarjetas y movimientos; aviso de versión nueva.
* Comando `importar_respaldo` para traer los datos de la versión 0.
* Despliegue en servidor propio con Docker Compose, Cloudflare Tunnel y respaldos diarios.
* CI (lint, pruebas, cobertura, migraciones en PostgreSQL, build) y releases automáticos con imágenes en GHCR.
