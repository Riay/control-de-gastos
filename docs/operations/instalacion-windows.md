# Instalación en tu PC con Windows

Modo **solo esta PC**: la app corre en tu computadora y la abres en `http://localhost:8080`. Nada queda expuesto a internet. Para usarla también desde el celular fuera de casa, al terminar sigue [despliegue.md](despliegue.md) (Cloudflare Tunnel).

Tiempo: unos 20 minutos la primera vez. Todo se escribe en **PowerShell**.

## 1. Instalar Docker Desktop (una sola vez)

1. Descarga **Docker Desktop for Windows**: <https://www.docker.com/products/docker-desktop/>.
2. Instálalo con la opción **Use WSL 2** marcada. Si Windows pide reiniciar, reinicia.
3. Abre Docker Desktop y espera a que abajo a la izquierda diga **Engine running**.
4. En **Settings → General**, marca **Start Docker Desktop when you sign in**. Así la app arranca sola al prender la PC.
5. Comprueba en PowerShell:

   ```powershell
   docker version
   docker compose version
   ```

   Ambos deben responder sin error.

> Si Docker dice que falta WSL, ejecuta `wsl --install` en PowerShell **como administrador**, reinicia y vuelve a abrir Docker Desktop.

## 2. Descargar el proyecto

Con Git ([git-scm.com](https://git-scm.com/download/win)):

```powershell
cd $HOME
git clone https://github.com/Riay/control-de-gastos.git
cd control-de-gastos\deploy
```

Sin Git: en GitHub → **Code → Download ZIP**, descomprímelo en `C:\Users\<tú>\control-de-gastos` y entra a la carpeta `deploy`.

## 3. Configurar

```powershell
Copy-Item .env.example .env
$secret = -join ((1..32) | ForEach-Object { '{0:x2}' -f (Get-Random -Maximum 256) })
$dbpass = -join ((1..24) | ForEach-Object { '{0:x2}' -f (Get-Random -Maximum 256) })
(Get-Content .env) -replace '^DJANGO_SECRET_KEY=$', "DJANGO_SECRET_KEY=$secret" `
                   -replace '^POSTGRES_PASSWORD=$', "POSTGRES_PASSWORD=$dbpass" | Set-Content .env
notepad .env
```

En el Bloc de notas revisa que:

- `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD` ya tengan un valor largo.
- `APP_TAG` sea la versión que quieres instalar (por ejemplo `0.2.0`; las versiones están en [Releases](https://github.com/Riay/control-de-gastos/releases)).
- El bloque **Modo A: solo esta PC** esté activo (sin `#`).

Guarda y cierra. Respalda el `.env` en un lugar seguro: sin `POSTGRES_PASSWORD` no podrás restaurar tus respaldos.

## 4. Arrancar

```powershell
docker compose pull
docker compose up -d
docker compose ps
```

Espera a que `api` y `web` digan **healthy** (la primera vez tarda 1 o 2 minutos). Si `pull` responde *denied* o *unauthorized*, las imágenes de GitHub siguen privadas: hazlas públicas (GitHub → tu perfil → **Packages** → cada paquete → **Package settings → Change visibility → Public**) o construye desde el código con `docker compose up -d --build`.

Crea tu usuario (contraseña de 12 caracteres o más):

```powershell
docker compose exec api python manage.py createsuperuser
```

## 5. Pasar tus datos de la versión anterior

1. En la app anterior (en Claude): **Ajustes → Descargar respaldo**. Se guarda en `Descargas`.
2. Impórtalo (cambia el nombre del archivo por el tuyo):

   ```powershell
   $archivo = "$HOME\Downloads\mis-finanzas-respaldo-2026-12-04.json"
   docker compose cp $archivo api:/tmp/respaldo.json
   docker compose exec api python manage.py importar_respaldo /tmp/respaldo.json --simular
   docker compose exec api python manage.py importar_respaldo /tmp/respaldo.json
   ```

   La primera ejecución solo cuenta lo que se importaría; la segunda guarda.

## 6. Usarla

1. Abre **<http://localhost:8080>** en Edge o Chrome e inicia sesión.
2. Instálala como app: en la barra de direcciones, ícono **Instalar** (o menú ⋯ → **Aplicaciones → Instalar este sitio como aplicación**). Queda en el menú Inicio y se abre en su propia ventana.
3. Revisa en **Tarjetas** que el mínimo y el "para no generar intereses" coincidan con la app de cada banco. Si alguno no cuadra, usa **Actualizar con mi banco**.

Uso diario:

| Quiero… | Dónde |
|---|---|
| Ver qué pago esta quincena y cuánto me queda | **Agenda** |
| Marcar un pago hecho, abonar o aplazar | **Agenda** → botón de la fila |
| Registrar un gasto del día | **Movimientos** |
| Capturar un estado de cuenta nuevo | **Tarjetas** → *Capturar estado de cuenta* |
| Corregir el saldo con lo que dice el banco | **Tarjetas** → *Actualizar con mi banco* |
| Agregar renta, nómina, colegiatura o un pago futuro | **Fijos** |

## 7. Actualizar a una versión nueva

Cuando salga una versión (la app avisa **"Hay una versión nueva"** solo después de actualizar el servidor):

```powershell
cd $HOME\control-de-gastos
git pull                           # trae docker-compose.yml y scripts de la versión nueva
cd deploy
$version = "0.5.0"                 # la versión nueva, sin la "v"
(Get-Content .env) -replace '^APP_TAG=.*', "APP_TAG=$version" | Set-Content .env
Select-String -Path .env -Pattern '^APP_TAG'   # debe mostrar la versión nueva
docker compose exec backup sh -c 'pg_dump --no-owner --clean --if-exists | gzip > /backups/pre-update-$(date +%Y%m%d-%H%M).sql.gz'
docker compose pull
docker compose up -d
```

Si descargaste el proyecto como ZIP en vez de `git clone`, vuelve a descargarlo y copia encima todo menos `deploy\.env` y `deploy\backups\`: las versiones nuevas pueden traer cambios en `docker-compose.yml`, no solo en las imágenes.

No edites `.env` con `notepad` en el mismo bloque de comandos: PowerShell no espera a que guardes y seguiría con la versión anterior. Las migraciones de la base de datos corren solas al arrancar. Después, regresa a la app: aparece **"Hay una versión nueva"** (o recarga con F5) → **Actualizar**. Para regresar a la versión anterior, pon el `APP_TAG` previo y repite `pull` y `up -d`.

## 8. Respaldos

- El servicio `backup` guarda un respaldo diario en `deploy\backups\` y conserva 30 días.
- Copia esa carpeta a OneDrive o a un disco externo: si el disco de la PC falla, se pierde junto con ella.
- Respaldo manual en cualquier momento:

  ```powershell
  docker compose exec backup sh -c 'pg_dump --no-owner --clean --if-exists | gzip > /backups/manual-$(date +%Y%m%d-%H%M).sql.gz'
  ```

- Restaurar un respaldo, desde la carpeta `deploy` (reemplaza los datos actuales):

  ```powershell
  docker compose stop api
  docker compose exec backup sh -c 'gunzip -c /backups/finanzas-AAAAMMDD-HHMM.sql.gz | psql -v ON_ERROR_STOP=1 -q'
  docker compose start api
  ```

## Problemas comunes

| Síntoma | Solución |
|---|---|
| `http://localhost:8080` no carga | Docker Desktop abierto y `docker compose ps` con todo *healthy*; si no, `docker compose logs api` |
| "CSRF verification failed" al entrar | Abre exactamente `http://localhost:8080` (no `127.0.0.1`), o cambia `PUBLIC_URL` en `.env` y ejecuta `docker compose up -d` |
| El puerto 8080 está ocupado | Cambia `WEB_PORT=8090` y `PUBLIC_URL=http://localhost:8090` en `.env`, luego `docker compose up -d` |
| Olvidé la contraseña | `docker compose exec api python manage.py changepassword <usuario>` |
| Quiero apagar todo | `docker compose stop` (los datos se conservan). Nunca uses `docker compose down -v`: borra la base de datos |
