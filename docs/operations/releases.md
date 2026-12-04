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

Totalmente automático desde v0.3.0:

1. Un PR con CI verde se fusiona a `main`.
2. El workflow **Release** abre el PR **"chore: release X.Y.Z"** con el CHANGELOG, lo fusiona solo, crea la etiqueta `vX.Y.Z` y el GitHub Release, y publica `ghcr.io/<owner>/control-de-gastos-{api,web}:X.Y.Z` y `:latest`.
3. En el servidor o PC: `APP_TAG=X.Y.Z`, `docker compose pull` y `docker compose up -d` (ver [instalacion-windows.md](instalacion-windows.md)).

Si el release no salió (por ejemplo, GitHub caído), vuelve a correrlo desde **Actions → Release → Run workflow**.

## Lista de verificación de un release

- [ ] CHANGELOG entendible para el usuario (no solo para desarrolladores)
- [ ] Si hay migración: ¿es reversible? ¿probada contra una copia de los datos reales?
- [ ] Si cambió una regla de dinero: `docs/domain/reglas-financieras.md` actualizado
- [ ] Variables nuevas en `deploy/.env.example`
- [ ] Después de desplegar: `/api/health/` muestra la versión nueva y los saldos cuadran con el banco

## Hotfix

Rama `fix/…` desde `main` → PR → merge → merge del PR de release (versión de parche) → `update.sh`. No hay ramas de mantenimiento: siempre se avanza.
