# Demo para clientes

Instancia pública con datos ficticios, separada de la instancia real.

| | Instancia real | Demo |
|---|---|---|
| URL | `finanzas.<dominio>` | `demo.<dominio>` |
| Base de datos | `db` (volumen `db-data`) | `db-demo` (volumen `db-demo-data`) |
| Servicios | `api`, `web` | `api-demo`, `web-demo`, `demo-reset` |
| Acceso | Cloudflare Access (PIN) + usuario propio | Cualquiera con su correo: código de Cloudflare Access y entra directo 30 min. Sin Access: liga de invitación (`invitar_demo`) |
| Admin de Django | Sí | No (`/admin/` responde 404) |
| Respaldos | Diarios | No: se restaura sola cada noche |

## Cómo está aislada

- Corre en la red Docker `demo` (`internal: true`). En esa red, `api-demo` responde como `api`, así que el nginx de `web-demo` le manda `/api` a la demo. La API real no está en esa red.
- Tiene su propia `DJANGO_SECRET_KEY` y su propia base de datos.
- `cargar_demo` se niega a correr si `DEMO_MODE` no es `true`, así no puede borrar la instancia real por error.
- Solo el contenedor `tunnel` entra a las dos redes.

## Invitaciones

Cada cliente recibe su propia liga. Entra sin usuario ni contraseña, y la sesión se cierra sola al vencer o al revocarla.

```powershell
docker compose exec api-demo python manage.py invitar_demo "Cliente X" --horas 24
docker compose exec api-demo python manage.py invitar_demo "Cliente Y" --minutos 30
docker compose exec api-demo python manage.py invitar_demo --listar       # estado, usos y último acceso
docker compose exec api-demo python manage.py invitar_demo --revocar 3    # corta el acceso ya
```

- La liga se muestra una sola vez: en la base solo se guarda su hash (SHA-256).
- Duración: de 5 minutos a 30 días.
- Todos los invitados comparten los mismos datos ficticios. Lo que capturen se borra en la restauración nocturna.
- La pantalla de acceso ya no muestra credenciales. `DEMO_PASSWORD` es solo para ti; si queda vacía, nadie entra con contraseña.

## Acceso abierto con código por correo (recomendado)

Cualquier persona escribe su correo, recibe el código de Cloudflare y entra directo a la demo, sin usuario ni contraseña, por 30 minutos.

1. **Access controls → Applications → (app de la demo) → Edit**.
2. Política: **Allow** → *Include* → **Everyone**. Quita los correos específicos.
3. *Session duration* de la política y de la aplicación: **30 minutes**.
4. Identity providers: solo **One-time PIN**, con *instant authentication*.

Cómo funciona: Access agrega el encabezado `Cf-Access-Authenticated-User-Email` a cada petición. `DemoAccessMiddleware` lo lee y abre una sesión como usuario `demo` que dura `DEMO_SESSION_MINUTES` (30 por omisión). Es seguro confiar en ese encabezado porque `web-demo` no publica puertos: la única entrada es el túnel. Si quitas Access, el encabezado ya no llega y la demo vuelve a pedir liga de invitación.

Quién entró:

```powershell
docker compose logs api-demo | Select-String "Acceso a la demo"
```

**Límite del plan gratuito:** Zero Trust Free permite 50 usuarios, y cada correo que entra ocupa un lugar. En **Zero Trust → Settings → Admin controls → Remove inactive users from seats** pon el periodo más corto para que los lugares se liberen solos.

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

La ruta queda pública; quien no tenga invitación solo ve la pantalla de acceso.

### 2. Variables y arranque (PowerShell en `D:\control-de-gastos\deploy`)

```powershell
$demoHost = "demo.riaytechscoders.com.mx"
$secret   = -join ((1..32) | ForEach-Object { '{0:x2}' -f (Get-Random -Maximum 256) })
$env_ = Get-Content .env | Where-Object { $_ -notmatch '^(COMPOSE_PROFILES|DEMO_HOST|DEMO_SECRET_KEY|DEMO_PASSWORD)=' }
$env_ + @(
  "COMPOSE_PROFILES=tunnel,demo",
  "DEMO_HOST=$demoHost",
  "DEMO_SECRET_KEY=$secret",
  "DEMO_PASSWORD=$(-join ((1..12) | ForEach-Object { '{0:x2}' -f (Get-Random -Maximum 256) }))"
) | Set-Content .env
docker compose pull
docker compose up -d
docker compose logs demo-reset --tail 5
```

En los logs debe aparecer `Demo cargada` y `Siguiente restauración`.

### 3. Probar

Crea una invitación de prueba (`invitar_demo "Prueba" --minutos 10`) y abre la liga en una ventana InPrivate. Entra directo y arriba aparece la franja amarilla con la hora en que vence el acceso.

## Operación

| Tarea | Comando |
|---|---|
| Restaurar ahora | `docker compose exec demo-reset python manage.py cargar_demo` |
| Apagar la demo | Quita `,demo` de `COMPOSE_PROFILES`, luego `docker compose up -d --remove-orphans` |
| Ver errores | `docker compose logs api-demo --tail 50` |
| La app dice "No se pudo conectar" con Access activo | La sesión de Access venció. Botón **Volver a entrar** (desde 0.6.2) o abre `https://<host>/api/health/` y mete el PIN. Tu correo debe estar en la política para entrar tú. |

La demo usa la misma versión (`APP_TAG`) que la instancia real: al actualizar (`APP_TAG` + `docker compose pull` + `up -d`) se actualizan las dos.
