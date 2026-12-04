# 0003. Instancia de un solo usuario, sin multi-tenencia

- Estado: aceptada
- Fecha: 2026-12-04

## Contexto

La app la usa una sola persona en su propio servidor.

## Decisión

Las tablas no llevan columna de dueño. Toda la API exige sesión iniciada. Para otra persona se levanta otra instancia (otro `docker compose` con su propia base).

## Consecuencias

- Positivas: modelo y consultas más simples; imposible filtrar datos entre usuarios por error.
- Negativas: convertirla en producto requiere agregar `owner` a cada modelo, una migración de datos y permisos por objeto.
- Revisión: si se decide compartir el hogar o abrirla a otros usuarios.
