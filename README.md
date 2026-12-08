# Control de Gastos · Mis Finanzas

[![CI](https://github.com/Riay/control-de-gastos/actions/workflows/ci.yml/badge.svg)](https://github.com/Riay/control-de-gastos/actions/workflows/ci.yml)
[![Release](https://github.com/Riay/control-de-gastos/actions/workflows/release.yml/badge.svg)](https://github.com/Riay/control-de-gastos/actions/workflows/release.yml)
[![Última versión](https://img.shields.io/github/v/release/Riay/control-de-gastos?color=1240e0&label=versi%C3%B3n)](https://github.com/Riay/control-de-gastos/releases)
![Python 3.13](https://img.shields.io/badge/python-3.13-1240e0)
![Django 5.2 LTS](https://img.shields.io/badge/django-5.2_LTS-1240e0)
![React 19](https://img.shields.io/badge/react-19-1240e0)

Aplicación personal para controlar gastos e ingresos, pagar tarjetas de crédito sin generar intereses de más y llegar a una meta de ahorro con fecha. Funciona en PC y celular como app instalable (PWA) y corre en un servidor propio.

| Problema | Qué hace la app |
|---|---|
| No sé cuánto me queda realmente este mes | Disponible en base a efectivo: lo gastado con tarjeta de crédito cuenta como deuda, no como salida |
| Cada banco calcula distinto el mínimo y los intereses | Motor de cálculo probado contra estados de cuenta reales (Banamex, Uno, DiDi…), incluye corte semanal |
| Olvido pagos y no sé qué tarjeta me cuesta más | Fechas límite, mínimo, "para no generar intereses" y costo mensual por tarjeta |
| Necesito aplazar un pago | Cotiza intereses del ciclo + cargo por atraso antes de decidir |

## Arquitectura

```mermaid
flowchart LR
    U([Yair<br/>PC · celular]) -->|HTTPS| CF[Cloudflare Tunnel]
    subgraph srv["Servidor propio · Docker Compose"]
        CF --> W[web<br/>Nginx + React PWA]
        W -->|/api| A[api<br/>Django + DRF · Gunicorn]
        A --> D[(PostgreSQL 16)]
        B[backup<br/>pg_dump diario] --> D
    end
    A -.usa.-> C[[finanzas_core<br/>motor financiero puro]]
```

- **`finanzas_core`**: todas las reglas de dinero (intereses con IVA, mínimo Banxico, ciclos mensual/semanal, MSI, aplazamientos). Python puro, sin Django: se prueba aislado y con datos reales.
- **API** (`/api/v1`): Django REST Framework, sesión + CSRF, un solo usuario.
- **Web**: React + TypeScript, instalable como app (PWA). Nunca cachea saldos.
- **Acceso remoto** sin abrir puertos: Cloudflare Tunnel. Respaldos diarios con rotación.

Detalle completo: [docs/architecture/overview.md](docs/architecture/overview.md) · Decisiones: [docs/adr](docs/adr)

## Estructura

```
control-de-gastos/
├── backend/
│   ├── finanzas_core/     # Motor financiero puro (dominio)
│   ├── apps/finance/      # Modelos, API, importador de respaldos
│   ├── apps/core/         # Salud del servicio y autenticación
│   ├── config/            # Settings por entorno (dev / test / prod)
│   └── tests/             # core/ (dominio) · api/ (integración)
├── frontend/              # React 19 + TypeScript + Vite, PWA
├── deploy/                # docker-compose, .env.example, scripts de respaldo y actualización
├── docs/                  # Arquitectura, ADRs, reglas financieras, operación
└── .github/               # CI, releases automáticos, Dependabot, plantillas
```

## Inicio rápido (desarrollo)

Requisitos: Python 3.13, Node 22.

```bash
# API
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver                              # http://localhost:8000

# Web (otra terminal)
cd frontend
npm install
npm run dev                                             # http://localhost:5173
```

Importar los datos de la versión anterior: [docs/operations/migracion-v0.md](docs/operations/migracion-v0.md).

## Calidad

| Verificación | Comando | En CI |
|---|---|---|
| Lint y formato | `ruff check . && ruff format --check .` | Sí |
| Pruebas + cobertura ≥ 85 % | `pytest --cov` | Sí |
| Migraciones al día | `python manage.py makemigrations --check` | Sí |
| Migraciones en PostgreSQL | `python manage.py migrate` | Sí |
| Tipos y pruebas del frontend | `npm run typecheck && npm test` | Sí |
| Imágenes Docker | `docker build` | Sí |

Las pruebas del motor usan montos de estados de cuenta reales, por ejemplo: Uno con corte semanal, saldo $1,360.53 y $146.25 ya pagados → falta para no generar intereses **$1,214.28**, mínimo **$125.86**. Son los mismos montos que muestra el banco.

## Versiones y despliegue

1. Cada cambio entra a `main` por PR con [Conventional Commits](https://www.conventionalcommits.org/es/) (`feat:`, `fix:`…).
2. `release-please` mantiene un PR de release con el CHANGELOG y la versión semántica calculada.
3. Al fusionarlo: etiqueta `vX.Y.Z`, GitHub Release e imágenes `ghcr.io/<owner>/control-de-gastos-{api,web}:X.Y.Z`.
4. En el servidor: `APP_TAG=X.Y.Z` y `./scripts/update.sh` (respalda, descarga y reinicia; las migraciones corren solas).
5. La app avisa "Hay una versión nueva" y se actualiza con un clic.

**¿Solo quieres usarla?** [Instalación en tu PC con Windows](docs/operations/instalacion-windows.md) (Docker Desktop, unos 20 minutos).

Guías: [Despliegue en servidor propio](docs/operations/despliegue.md) · [Demo para clientes](docs/operations/demo.md) · [Proceso de releases](docs/operations/releases.md) · [Contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md) · [Roadmap](docs/roadmap.md)

## Licencia

Proyecto personal. Todos los derechos reservados.
