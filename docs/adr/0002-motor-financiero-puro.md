# 0002. Reglas de dinero en un paquete Python puro (`finanzas_core`)

- Estado: aceptada
- Fecha: 2026-12-04

## Contexto

Los cálculos (intereses con IVA, mínimo Banxico, cortes semanales, MSI, aplazamientos) son la parte más delicada. Un error cuesta dinero real. En la versión 0 estaban mezclados con la interfaz.

## Decisión

Todas las reglas viven en `backend/finanzas_core`: funciones puras sobre `dataclasses` inmutables y `Decimal`, sin Django ni base de datos. `apps.finance.services` traduce modelos a tipos del dominio.

## Consecuencias

- Positivas: pruebas rápidas (milisegundos) con montos de estados de cuenta reales; reutilizable desde API, comandos o tareas programadas; un solo lugar que cambiar.
- Negativas: una capa de traducción ORM ⇄ dominio.
- Regla: ningún `views.py` ni componente de React calcula intereses o mínimos.
