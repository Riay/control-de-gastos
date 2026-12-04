# 0007. SemVer automático con Conventional Commits y release-please

- Estado: aceptada
- Fecha: 2026-12-04

## Contexto

Se quieren liberar versiones con funciones nuevas de forma predecible, con historial legible y con la posibilidad de regresar a una versión anterior.

## Decisión

- Commits con [Conventional Commits](https://www.conventionalcommits.org/es/).
- `release-please` calcula la versión, escribe el `CHANGELOG.md` y sincroniza el número de versión en `version.txt`, `frontend/package.json`, `backend/pyproject.toml` y `APP_VERSION`.
- Cada release publica imágenes inmutables `:X.Y.Z` en GHCR. El servidor fija la versión con `APP_TAG`.

## Consecuencias

- Positivas: rollback = cambiar `APP_TAG` y volver a correr `update.sh` (más restaurar el respaldo si hubo migración destructiva); la versión se ve al pie de la app.
- Negativas: exige disciplina en los mensajes de commit (se revisa en el PR).

## Actualización (2026-12-04)

El PR de release se fusiona automáticamente dentro del mismo workflow, a petición de Yair, para no tener que aprobar cada versión a mano. El control sigue en dos lugares: los PRs de funcionalidades necesitan CI verde para entrar a `main`, y cada instalación decide cuándo pasar a la versión nueva con `APP_TAG`.
