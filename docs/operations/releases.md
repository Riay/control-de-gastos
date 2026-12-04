# Proceso de releases

## Ramas y commits

```mermaid
gitGraph
    commit id: "v0.1.0" tag: "v0.1.0"
    branch feat/importar-debito
    commit id: "feat: leer PDF de Hey"
    commit id: "test: casos reales"
    checkout main
    merge feat/importar-debito id: "PR #12"
    branch fix/minimo-semanal
    commit id: "fix: mínimo Uno"
    checkout main
    merge fix/minimo-semanal id: "PR #13"
    commit id: "chore(main): release 0.2.0" tag: "v0.2.0"
```

- `main` siempre se puede desplegar. Se protege: merge solo por PR con CI verde.
- Ramas cortas: `feat/…`, `fix/…`, `docs/…`, `refactor/…`, `chore/…`.
- Mensajes con [Conventional Commits](https://www.conventionalcommits.org/es/). El tipo decide la versión:

| Commit | Ejemplo | Versión |
|---|---|---|
| `fix:` | `fix: mínimo de tarjeta semanal tras el corte` | 0.1.0 → 0.1.1 |
| `feat:` | `feat: importar estados de cuenta de débito` | 0.1.0 → 0.2.0 |
| `feat!:` o `BREAKING CHANGE:` | `feat!: API v2 de movimientos` | 0.x → 1.0.0 |
| `docs:`, `refactor:`, `test:`, `chore:` | — | No generan versión |

## Liberar

1. Haz merge de tus PRs a `main`.
2. release-please abre o actualiza el PR **"chore(main): release X.Y.Z"** con el CHANGELOG.
3. Revisa el CHANGELOG y haz merge de ese PR.
4. Automáticamente: etiqueta `vX.Y.Z`, GitHub Release e imágenes `ghcr.io/<owner>/control-de-gastos-{api,web}:X.Y.Z` y `:latest`.
5. En el servidor: `APP_TAG=X.Y.Z` y `./scripts/update.sh`.

## Lista de verificación de un release

- [ ] CHANGELOG entendible para el usuario (no solo para desarrolladores)
- [ ] Si hay migración: ¿es reversible? ¿probada contra una copia de los datos reales?
- [ ] Si cambió una regla de dinero: `docs/domain/reglas-financieras.md` actualizado
- [ ] Variables nuevas en `deploy/.env.example`
- [ ] Después de desplegar: `/api/health/` muestra la versión nueva y los saldos cuadran con el banco

## Hotfix

Rama `fix/…` desde `main` → PR → merge → merge del PR de release (versión de parche) → `update.sh`. No hay ramas de mantenimiento: siempre se avanza.
