# Reglas financieras

Fuente de verdad de los cálculos. Implementación: `backend/finanzas_core`. Pruebas: `backend/tests/core`. Si cambias una regla, cambia este documento en el mismo PR.

## Glosario

| Término | Significado |
|---|---|
| Corte | Fecha en que el banco cierra el periodo y emite el estado de cuenta |
| Fecha límite | Último día para pagar sin cargo por atraso |
| Saldo revolvente | Deuda que genera intereses: saldo total menos lo pendiente de compras a MSI |
| Para no generar intereses | Lo que falta pagar del estado de cuenta para no pagar intereses el siguiente periodo |
| Mínimo | Pago mínimo para no caer en atraso |
| Pagado previo | Abonos que el banco ya aplicó a un estado y no están registrados en la app |

## Intereses

```
tasa_ciclo = tasa_anual / 100 / 12 × 1.16      (ciclo mensual)
tasa_ciclo = tasa_anual / 100 × 7 / 360 × 1.16 (ciclo semanal)
intereses  = saldo_revolvente × tasa_ciclo
```

El 1.16 es el IVA sobre intereses. Ejemplo (DiDi, 119 % anual, $2,649.52): 2,649.52 × 1.19 / 12 × 1.16 = **$304.78** al mes.

## Pago mínimo estimado

Se usa cuando no hay estado de cuenta vigente:

```
mínimo = min(saldo, max(1.5 % × revolvente + intereses_del_ciclo,
                        1.25 % × límite,
                        minimo_pct × revolvente)) + mensualidades MSI
```

`minimo_pct` es propio de cada tarjeta (Uno: 20 %). Si el banco publica una regla distinta, se captura en la tarjeta.

## Estado de cuenta vigente

Un estado es vigente si **no ha ocurrido otro corte** después de él y **no ha pasado la fecha límite** (o es de pago inmediato). Mientras es vigente, sus montos reales ganan sobre los estimados:

```
para_no_intereses = no_intereses_estado − pagado_previo − abonos_después_del_corte
mínimo            = mínimo_estado        − pagado_previo − abonos_después_del_corte
saldo             = saldo_estado − pagado_previo + cargos − abonos (después del corte)
```

Ejemplo real (Uno, corte 30 nov, límite 6 dic): saldo $1,360.53, pagado previo $146.25, mínimo 20 % = $272.11 → para no generar intereses **$1,214.28**, mínimo **$125.86**.

## Sincronización con el banco

El saldo copiado de la app del banco es el ancla más reciente si es igual o posterior al corte. Se suman los cargos y se restan los abonos con fecha **posterior** al día de la sincronización. Si el disponible del banco es menor que `límite − saldo`, la diferencia son cargos en proceso y cuentan como deuda.

## Ciclo semanal

- `corte_ancla`: cualquier corte conocido; los demás son ±7 días.
- `fecha_límite = corte + dias_pago`.
- Un estado deja de ser vigente al llegar el siguiente corte (7 días después).

## Meses sin intereses

Cada compra a `n` meses aporta `monto / n` al mes hasta completar `n` mensualidades (contadas por mes calendario desde la compra). Lo pendiente de MSI no genera intereses y no cuenta en el revolvente.

## Aplazar un pago

```
costo = intereses de un ciclo sobre el revolvente + cargo por atraso
```

- Se cobra un ciclo completo: al no pagar a tiempo se pierde el periodo de gracia.
- El cargo por atraso solo aplica si el mínimo queda sin cubrir en su fecha. Por defecto se usa `cargo_atraso` de la tarjeta (Uno: $39.69); se puede escribir otro.
- Ejemplo (Uno, revolvente $1,214.28 a 52 %): 1,214.28 × 0.52 × 7/360 × 1.16 = **$14.24** + $39.69.

## Resumen del mes (base efectivo)

```
disponible = ingresos − gastos en efectivo o débito − pagos a tarjetas − ahorro
```

Un gasto con tarjeta de crédito **no** resta del disponible: se vuelve deuda y resta cuando se paga la tarjeta. Los movimientos programados o con fecha futura no cuentan hasta que ocurren.

## Fijos y programados

Frecuencias: única, semanal, catorcenal, quincenal (dos días del mes), mensual, bimestral y anual. Un día que no existe en el mes se ajusta al último día (31 → 30 o 28/29). `num_pagos` limita el total de ocurrencias. Los ajustes de una ocurrencia (aplazar, omitir, otro monto) se guardan por su fecha original.

## Redondeo

`Decimal` en todos los cálculos y redondeo a centavos *half-up* solo al final, como los bancos.
