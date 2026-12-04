# Cómo trabajar en el proyecto

## Flujo

1. Crea un issue (o toma uno) y una rama corta desde `main`: `feat/agenda-quincenal`.
2. Commits con [Conventional Commits](https://www.conventionalcommits.org/es/): `feat: …`, `fix: …`, `docs: …`.
3. Abre un PR con la plantilla llena. El CI debe quedar verde.
4. Merge con *squash*: el título del PR se vuelve el commit, así que también debe seguir la convención.

Proceso de versiones: [docs/operations/releases.md](docs/operations/releases.md).

## Comandos

```bash
make setup     # venv + dependencias de backend y frontend
make dev       # API en :8000 y web en :5173
make test      # pruebas de backend (con cobertura) y frontend
make lint      # ruff + typecheck
make fmt       # formatea el backend
```

En Windows, usa `make` desde WSL o Git Bash, o corre los comandos equivalentes del README.

## Convenciones

| Tema | Regla |
|---|---|
| Dinero | Siempre `Decimal` en Python y `string` en la API. Nunca `float` para guardar o sumar montos. |
| Reglas financieras | Solo en `finanzas_core`, con prueba que use un caso real. Actualiza `docs/domain/reglas-financieras.md`. |
| Consultas | Sin N+1: `select_related` / `values_list`. Si agregas un listado, agrega una prueba con `django_assert_max_num_queries`. |
| API | Versionada en `/api/v1`. Un cambio incompatible requiere `/api/v2` y `feat!:`. |
| Migraciones | Una por PR, con nombre descriptivo (`-n`). Que sean reversibles; si no, explícalo en el PR. |
| Idioma | Interfaz, mensajes de error y documentación en español de México. Nombres de código en inglés salvo términos del dominio (`corte`, `minimo`). |
| Frontend | Estados de carga, vacío y error en cada vista. Contraste AA, foco visible, labels en todos los campos. |
| Decisiones | Lo que sea caro de revertir va en un ADR (`docs/adr`). |
