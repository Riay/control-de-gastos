# Despliegue en servidor propio

Tiempo estimado la primera vez: 30–45 minutos.

## 1. Requisitos

| | Opción recomendada | Alternativa |
|---|---|---|
| Equipo | Mini PC o PC con Linux (Ubuntu Server 24.04) encendida 24/7 | PC con Windows 10/11 y Docker Desktop (WSL2) |
| Software | Docker Engine + plugin Compose | Docker Desktop |
| Red | Internet saliente; **no** hay que abrir puertos | Igual |
| Dominio | Un dominio administrado en Cloudflare (plan gratis) | — |

> Windows Server 2019/2022 no corre contenedores Linux de forma nativa. Usa una VM Linux (Hyper-V) o la alternativa con Windows 10/11.

La app solo responde mientras el equipo esté encendido. Configura la BIOS para encender al volver la luz y desactiva la suspensión.

## 2. Crear el túnel en Cloudflare

1. Cloudflare → **Zero Trust** → **Networks** → **Tunnels** → *Create a tunnel* → tipo **Cloudflared**.
2. Nombre: `mis-finanzas`. En "Install connector", elige **Docker** y copia solo el token (la cadena después de `--token`).
3. **Public Hostname**: subdominio `finanzas`, tu dominio, *Service* `HTTP` → `web:8080`.
4. Recomendado: **Access** → *Applications* → *Self-hosted* para `finanzas.tudominio.com`, con la política "correo = el tuyo". Así, antes de ver el login, Cloudflare pide un código enviado a tu correo.

## 3. Instalar

```bash
git clone https://github.com/<tu-usuario>/control-de-gastos.git
cd control-de-gastos/deploy
cp .env.example .env
```

Llena `.env`:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"   # DJANGO_SECRET_KEY
python3 -c "import secrets; print(secrets.token_hex(24))"   # POSTGRES_PASSWORD
```

- Comenta el bloque **Modo A** y activa el **Modo B** (servidor con túnel):
  - `COMPOSE_PROFILES=tunnel`
  - `PUBLIC_HOST=finanzas.tudominio.com`
  - `PUBLIC_URL=https://finanzas.tudominio.com`
  - `SECURE_COOKIES=true`
  - `CLOUDFLARE_TUNNEL_TOKEN`: el token del paso 2
- `APP_TAG`: la versión a instalar, por ejemplo `0.2.0`

¿Solo quieres usarla en tu PC con Windows, sin túnel? Sigue [instalacion-windows.md](instalacion-windows.md).

Si el repositorio es privado, autentica Docker con GHCR una vez (token con permiso `read:packages`):

```bash
echo <TOKEN> | docker login ghcr.io -u <tu-usuario> --password-stdin
```

Arranca:

```bash
docker compose --env-file .env up -d
docker compose ps                                   # todos "healthy"
docker compose exec api python manage.py createsuperuser
```

Abre `https://finanzas.tudominio.com`, entra y, en el navegador, elige **Instalar app** (Chrome/Edge en PC, "Agregar a pantalla de inicio" en el celular).

> Sin imágenes publicadas todavía (antes del primer release) usa `docker compose up -d --build`, que construye desde el código.

## 4. Pasar los datos de la versión anterior

Ver [migracion-v0.md](migracion-v0.md).

## 5. Actualizar a una versión nueva

```bash
cd control-de-gastos/deploy
# edita APP_TAG=0.2.0 en .env
./scripts/update.sh          # respaldo previo → pull → up -d (las migraciones corren solas)
```

Volver a la versión anterior: pon el `APP_TAG` previo y corre `./scripts/update.sh`. Si la versión nueva traía una migración que cambió datos, restaura también el respaldo `pre-update-*` (paso 6).

## 6. Respaldos

- Automático: un `finanzas-AAAAMMDD-HHMM.sql.gz` diario en `deploy/backups/`, con `BACKUP_KEEP_DAYS` días de retención.
- Antes de cada actualización: `pre-update-*.sql.gz`.
- **Copia fuera del equipo**: sincroniza `deploy/backups/` con OneDrive, Google Drive o un disco externo. Un respaldo en el mismo disco no te salva si el disco falla.
- Restaurar: `./scripts/restore.sh backups/finanzas-AAAAMMDD-HHMM.sql.gz`.
- Prueba una restauración una vez al trimestre.

## 7. Diagnóstico

| Síntoma | Revisa |
|---|---|
| La página no carga desde fuera | `docker compose logs tunnel`; el túnel debe estar "Healthy" en Cloudflare |
| Error 502 | `docker compose logs api`; quizá falló una migración (la versión nueva no arranca) |
| "CSRF verification failed" | `PUBLIC_HOST` debe coincidir exactamente con el dominio que usas |
| No puedo iniciar sesión por HTTP local | Con `SECURE_COOKIES=true` las cookies son `Secure`: entra siempre por el dominio HTTPS |
| Versión actual | Pie de la app o `curl https://finanzas.tudominio.com/api/health/` |
