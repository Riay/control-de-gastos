# Migración desde la versión 0 (artifact)

La versión 0 guarda los datos en Claude. Se exportan a un JSON y se importan con un comando.

## 1. Exportar

En la app anterior: **Ajustes → Respaldo → Descargar respaldo**. Se descarga `mis-finanzas-respaldo-AAAA-MM-DD.json`.

## 2. Validar sin guardar

```bash
# desarrollo
python manage.py importar_respaldo mis-finanzas-respaldo-2026-12-04.json --simular

# servidor (Docker)
docker compose cp mis-finanzas-respaldo-2026-12-04.json api:/tmp/respaldo.json
docker compose exec api python manage.py importar_respaldo /tmp/respaldo.json --simular
```

Muestra cuántas categorías, tarjetas, estados de cuenta, fijos, deudas, metas y movimientos se importarían.

## 3. Importar

Quita `--simular`. Si la base ya tiene datos, agrega `--reemplazar` (borra todo e importa de nuevo). Todo corre en una transacción: si algo falla, no queda nada a medias.

## 4. Verificar

En **Tarjetas**, el mínimo y el "para no generar intereses" deben coincidir con la versión 0 y con la app de cada banco.

## Qué se importa

| Versión 0 | Versión nueva |
|---|---|
| Tarjetas (incluye ciclo semanal, % mínimo, cargo por atraso, plan de pago) | `Card` |
| Estados de cuenta (incluye "ya pagado" y MSI) | `Statement` |
| "Actualizar con mi banco" | `BankSync` (la más reciente) |
| Aplazamiento activo | `Deferral` |
| Fijos y programados (con ajustes por ocurrencia) | `Recurring` |
| Movimientos de todos los meses | `Movement` (el id anterior queda en `legacy_id`) |
| Deudas y metas | `Debt`, `Goal` |
| Convenios de liquidación | Se reportan; entran en v0.3 |
| Reglas de categorías del importador PDF | Entran con el importador (v0.2) |
