# Demo para clientes

Instancia pública con datos ficticios, separada de la instancia real.

| | Instancia real | Demo |
|---|---|---|
| URL | `finanzas.<dominio>` | `demo.<dominio>` |
| Base de datos | `db` (volumen `db-data`) | `db-demo` (volumen `db-demo-data`) |
| Servicios | `api`, `web` | `api-demo`, `web-demo`, `demo-reset` |
| Acceso | Cloudflare Access (PIN) + usuario propio | Usuario `demo` / contraseña `demo`, visibles en la pantalla de acceso |
| Admin de Django | Sí | No (`/admin/` responde 404) |
| Respaldos | Diarios | No: se restaura sola cada noche |

## Cómo está aislada

- Corre en la red Docker `demo` (`internal: true`). En esa red, `api-demo` responde como `api`, así que el nginx de `web-demo` le manda `/api` a la demo. La API real no está en esa red.
- Tiene su propia `DJANGO_SECRET_KEY` y su propia base de datos.
- `cargar_demo` se niega a correr si `DEMO_MODE` no es `true`, así no puede borrar la instancia real por error.
- Solo el contenedor `tunnel` entra a las dos redes.

## Datos

`python manage.py cargar_demo` borra todo y carga un caso ficticio con fechas relativas a hoy:

- 3 cuentas: débito de nómina, BBVA Azul (con MSI de una laptop) y Nu.
- 7 fijos: nómina quincenal, renta, colegiatura, internet, celular, gimnasio y streaming.
- Gastos variables de las últimas 6 semanas, pagos a tarjetas, ahorro y abonos.
- 2 deudas sin fecha y una meta de viaje.

El servicio `demo-reset` corre `cargar_demo --programar`: carga los datos si la demo está vacía y los restaura todos los días a las 03:00 (hora de la Ciudad de México).

## Instalación (PC con Windows, túnel ya funcionando)

### 1. Ruta en Cloudflare

En **Networks → Tunnels → mis-finanzas → Routes → Add route → Published application**:

| Campo | Valor |
|---|---|
| Subdomain | `demo` |
| Domain | `riaytechscoders.com.mx` |
| Service URL | `http://web-demo:8080` |

No le pongas política de Access: el cliente entra directo.

### 2. Variables y arranque (PowerShell en `D:\control-de-gastos\deploy`)

```powershell
$demoHost = "demo.riaytechscoders.com.mx"
$secret   = -join ((1..32) | ForEach-Object { '{0:x2}' -f (Get-Random -Maximum 256) })
$env_ = Get-Content .env | Where-Object { $_ -notmatch '^(COMPOSE_PROFILES|DEMO_HOST|DEMO_SECRET_KEY|DEMO_PASSWORD)=' }
$env_ + @(
  "COMPOSE_PROFILES=tunnel,demo",
  "DEMO_HOST=$demoHost",
  "DEMO_SECRET_KEY=$secret",
  "DEMO_PASSWORD=demo"
) | Set-Content .env
docker compose pull
docker compose up -d
docker compose logs demo-reset --tail 5
```

En los logs debe aparecer `Demo cargada` y `Siguiente restauración`.

### 3. Probar

Abre `https://demo.riaytechscoders.com.mx`. La pantalla de acceso muestra las credenciales y arriba de la app aparece la franja amarilla "Demo con datos ficticios".

## Operación

| Tarea | Comando |
|---|---|
| Restaurar ahora | `docker compose exec demo-reset python manage.py cargar_demo` |
| Apagar la demo | Quita `,demo` de `COMPOSE_PROFILES`, luego `docker compose up -d --remove-orphans` |
| Ver errores | `docker compose logs api-demo --tail 50` |

La demo usa la misma versión (`APP_TAG`) que la instancia real: al actualizar (`APP_TAG` + `docker compose pull` + `up -d`) se actualizan las dos.
