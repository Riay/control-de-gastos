# 0001. Django/DRF + React PWA en lugar de Rust o app nativa

- Estado: aceptada
- Fecha: 2026-12-04

## Contexto

La versión 0 fue un único HTML dentro de Claude. Se necesita una app propia, accesible desde PC (prioridad) y celular, que se pueda versionar y desplegar, y que sirva como pieza de portafolio. Lo difícil del sistema son las reglas financieras, no el rendimiento: un usuario y unos miles de movimientos al año.

## Opciones consideradas

| | Django/DRF + React PWA | Rust (Axum) + React PWA | Tauri (Rust) local + sincronización |
|---|---|---|---|
| Velocidad de entrega | Alta: stack que el autor domina | Baja: curva de Rust | Baja: app local + servidor de sincronización |
| PC y celular | Una base de código instalable | Igual | Escritorio nativo; móvil aún inmaduro |
| Rendimiento necesario | Sobra | Sobra | Sobra |
| Riesgo | Bajo | Entregas lentas | Conflictos de sincronización |

## Decisión

Django 5.2 LTS + DRF para la API y React 19 + TypeScript como PWA. La PWA se instala como aplicación en Windows y en el celular, con una sola base de código.

## Consecuencias

- Positivas: entregas rápidas; admin de Django para correcciones de datos; ecosistema maduro para pruebas y seguridad.
- Negativas: dos lenguajes (Python + TypeScript).
- Revisión: si se quiere app de escritorio nativa, envolver la misma PWA con Tauri sin reescribir el frontend. Un componente en Rust solo se justifica con una necesidad medible (por ejemplo, el parseo de PDF).
