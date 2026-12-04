# 0005. Servidor propio con Docker Compose y Cloudflare Tunnel

- Estado: aceptada
- Fecha: 2026-12-04

## Contexto

El autor prefiere hospedar en un equipo propio. Necesita acceso desde el celular fuera de casa, con HTTPS y sin exponer su red.

## Decisión

Docker Compose con cinco servicios (`db`, `api`, `web`, `tunnel`, `backup`). El acceso externo entra por `cloudflared`, que abre un túnel saliente: no se abren puertos en el router y el TLS lo pone Cloudflare. Opcional: Cloudflare Access (correo + código) delante de la app como segunda barrera.

## Consecuencias

- Positivas: costo cero de hosting; HTTPS válido; IP de casa oculta; la misma composición corre en cualquier host con Docker.
- Negativas: si el equipo está apagado o sin internet, la app no responde. Los respaldos dependen del disco local, así que hay que copiarlos fuera (ver despliegue).
- Revisión: si la disponibilidad importa más, mover la misma composición a un VPS sin cambios de código.
