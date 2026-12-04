# 0006. Sin conexión directa a bancos

- Estado: aceptada
- Fecha: 2026-12-04

## Contexto

Los bancos mexicanos no ofrecen APIs abiertas para personas. Los agregadores implican compartir credenciales o costos mensuales.

## Decisión

Los datos entran por captura manual, por PDF de estado de cuenta o movimientos, o por "Actualizar con mi banco" (saldo, disponible y límite copiados de la app del banco). La app nunca guarda credenciales bancarias.

## Consecuencias

- Positivas: superficie de ataque mínima; ningún tercero ve los datos.
- Negativas: requiere disciplina de captura. Se compensa con la importación de PDF y la sincronización de saldo, que detecta diferencias.
