# Arquitectura

Documento vivo. Sigue el modelo C4 (contexto → contenedores → componentes) y agrega datos, flujos y despliegue. Las razones de cada decisión están en [`docs/adr`](../adr).

## 1. Contexto

```mermaid
flowchart TB
    yair([Yair<br/>único usuario])
    app[Mis Finanzas<br/>gastos, tarjetas, metas]
    banco[Apps y estados de cuenta<br/>de los bancos]
    gh[GitHub<br/>código, CI, imágenes]

    yair -->|registra movimientos,<br/>consulta pagos| app
    yair -->|copia saldos y<br/>sube estados de cuenta| banco
    banco -.datos capturados por Yair.-> app
    gh -->|imágenes versionadas| app
```

No hay integración directa con los bancos: los datos entran por captura manual, PDF o la sincronización de saldo. Así no se guardan credenciales bancarias (ver [ADR-0006](../adr/0006-sin-integracion-bancaria.md)).

## 2. Contenedores

```mermaid
flowchart LR
    subgraph cliente[Dispositivo]
        pwa[PWA React<br/>TypeScript · TanStack Query]
    end
    subgraph srv[Servidor propio · Docker Compose]
        cf[cloudflared<br/>túnel saliente]
        web[web · Nginx<br/>estáticos + proxy /api]
        api[api · Django 5.2 + DRF<br/>Gunicorn]
        db[(db · PostgreSQL 16)]
        bk[backup · pg_dump diario]
    end
    pwa -->|HTTPS · cookie de sesión + CSRF| cf --> web
    web -->|/api /admin /static| api --> db
    bk --> db
```

| Contenedor | Responsabilidad | Escala / límites |
|---|---|---|
| `web` | Sirve el SPA, cabeceras de seguridad (CSP, nosniff, DENY), reenvía `/api` | Estático; HTML y `sw.js` sin caché |
| `api` | Autenticación, validación, persistencia, orquesta el motor | 3 workers Gunicorn sobra para un usuario |
| `db` | Fuente de verdad | Volumen `db-data`; respaldos en `deploy/backups` |
| `cloudflared` | Expone el servicio por HTTPS sin abrir puertos | Requiere internet saliente |
| `backup` | `pg_dump` diario comprimido, rotación por días | `BACKUP_KEEP_DAYS` |

## 3. Componentes del backend

```mermaid
flowchart TB
    subgraph api[apps.finance]
        views[views.py<br/>ViewSets DRF] --> ser[serializers.py<br/>validación de entrada]
        views --> svc[services.py<br/>ORM ⇄ dominio, sin N+1]
        svc --> models[models.py]
        cmd[importar_respaldo<br/>migración desde v0] --> models
    end
    subgraph core[finanzas_core · Python puro]
        cards[cards.py<br/>estado de tarjeta]
        cycles[cycles.py<br/>cortes y fechas límite]
        deferral[deferral.py<br/>costo de aplazar]
        rec[recurring.py<br/>ocurrencias de fijos]
        sum[summary.py<br/>resumen base efectivo]
    end
    svc --> cards & sum
    views --> deferral
    cards --> cycles
```

Regla de dependencias: `finanzas_core` no importa nada de Django. Las vistas no calculan dinero: llaman a `services`, que traduce modelos a tipos del dominio. Un cambio de regla financiera se hace en un solo lugar y se prueba sin base de datos.

## 4. Modelo de datos

```mermaid
erDiagram
    Card ||--o{ Statement : "estados de cuenta"
    Card ||--o{ BankSync : "saldos del banco"
    Card ||--o| Deferral : "aplazamiento activo"
    Card ||--o{ Movement : "medio (cargos)"
    Card ||--o{ Movement : "destino (pagos)"
    Category ||--o{ Movement : clasifica
    Category ||--o{ Recurring : clasifica
    Recurring ||--o{ Movement : "ocurrencias pagadas"
    Debt ||--o{ Movement : abonos
    Goal ||--o{ Movement : aportaciones

    Card {
        string tipo "credito | debito"
        string ciclo "mensual | semanal"
        int dia_corte
        int dia_pago
        date corte_ancla "solo semanal"
        int dias_pago "solo semanal"
        decimal tasa_anual
        decimal minimo_pct
        decimal cargo_atraso
        string plan_modo "minimo | fijo | total"
    }
    Statement {
        date corte
        date limite_pago
        decimal saldo
        decimal pagado_previo
        decimal no_intereses
        decimal minimo
        json msi
    }
    Movement {
        date fecha
        string tipo "gasto | ingreso | pago | ahorro"
        decimal monto
        int meses "MSI"
        bool programado
        date ocurrencia
    }
    Recurring {
        string frecuencia
        int dia
        int dia2
        int num_pagos
        json ajustes "por fecha original"
    }
```

- Montos en `DecimalField(12, 2)` y `Decimal` en todo el dominio; la API los entrega como texto para no perder centavos.
- El efectivo es `medio = NULL`; no es una tarjeta.
- Las ocurrencias de un fijo **se calculan**, no se guardan. Pagar una crea un `Movement` con `recurrente` + `ocurrencia` (fecha original); aplazar u omitir se guarda en `Recurring.ajustes`.
- Restricciones en base de datos: un estado por corte, un pago siempre tiene tarjeta destino, una tarjeta semanal siempre tiene corte ancla.

## 5. Flujos clave

### Registrar un pago a tarjeta

```mermaid
sequenceDiagram
    actor Y as Yair
    participant W as PWA
    participant A as API
    participant S as services
    participant C as finanzas_core
    participant D as PostgreSQL

    Y->>W: Pago $125.86 a Uno desde Hey
    W->>A: POST /api/v1/movimientos/ (X-CSRFToken)
    A->>A: valida (destino es crédito)
    A->>D: INSERT movement
    A-->>W: 201
    W->>A: GET /api/v1/tarjetas/ (invalidación de caché)
    A->>S: statuses_for(tarjetas)
    S->>D: 3 consultas: estados, sincronizaciones, movimientos
    S->>C: card_status(...)
    C-->>S: mínimo $0.00 · sin intereses $1,088.42
    A-->>W: tarjetas con estado
```

### Liberar una versión

```mermaid
sequenceDiagram
    actor Y as Yair
    participant GH as GitHub
    participant RP as release-please
    participant R as GHCR
    participant S as Servidor

    Y->>GH: PR "feat: importar estados de débito"
    GH->>GH: CI (lint, pruebas, build)
    Y->>GH: merge a main
    GH->>RP: actualiza PR de release (0.2.0 + CHANGELOG)
    Y->>GH: merge del PR de release
    RP->>GH: tag v0.2.0 + GitHub Release
    GH->>R: imágenes api/web :0.2.0 y :latest
    Y->>S: APP_TAG=0.2.0 · scripts/update.sh
    S->>S: respaldo → pull → up -d → migrate
```

## 6. Despliegue

```mermaid
flowchart TB
    internet((Internet)) -->|HTTPS finanzas.tudominio.com| edge[Cloudflare<br/>TLS + Access opcional]
    edge <-->|túnel saliente| cfd
    subgraph host[Servidor propio · Linux o Windows + WSL2]
        cfd[cloudflared] --> web[web :8080]
        web --> api[api :8000]
        api --> db[(db :5432)]
        bk[backup] --> db
        bk --> fs[[./backups/*.sql.gz]]
        lo[127.0.0.1:8080<br/>solo diagnóstico local]
        lo -.-> web
    end
```

Ningún puerto queda abierto hacia internet. `db` y `api` no publican puertos fuera de la red de Docker. Procedimiento: [operations/despliegue.md](../operations/despliegue.md).

## 7. Atributos de calidad

| Atributo | Cómo se cumple |
|---|---|
| Exactitud del dinero | `Decimal` de punta a punta; pruebas con estados de cuenta reales; cobertura mínima en CI |
| Seguridad | Sesión HttpOnly + CSRF, cookies `Secure` en prod, límite de intentos de login, CSP estricta, sin puertos abiertos, secretos solo en `.env` ([SECURITY.md](../../SECURITY.md)) |
| Disponibilidad | `restart: unless-stopped`, healthchecks; migraciones fallidas impiden arrancar la versión nueva |
| Recuperación | Respaldo diario + respaldo previo a cada actualización; `restore.sh` |
| Rendimiento | Estado de N tarjetas en 3 consultas (prueba que limita el número de queries); índices por fecha y medio |
| Mantenibilidad | Dominio aislado, ADRs, Conventional Commits, CHANGELOG automático, Dependabot |
