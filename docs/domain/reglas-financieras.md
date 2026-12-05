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

Un estado es vigente mientras **no haya ocurrido otro corte** después de él, aunque ya haya pasado su fecha límite (los bancos lo usan así hasta el siguiente corte). Si pasó la fecha límite y el mínimo no está cubierto, se marca **vencido**. Mientras es vigente, sus montos reales ganan sobre los estimados:

```
para_no_intereses = no_intereses_estado − pagado_previo − abonos_después_del_corte
mínimo            = mínimo_estado        − pagado_previo − abonos_después_del_corte
saldo             = saldo_estado − pagado_previo + cargos − abonos (después del corte)
```

Ejemplo real (NOW Invex, corte 12 nov, límite 2 dic, mínimo $1,800 pagado el 3 dic): al 4 dic el estado sigue vigente, el mínimo queda cubierto y la deuda es 23,343.93 − 1,800 = **$21,543.93**. El pago registrado ya se resta: no se repite en "Ya pagado".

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

## Agenda por quincena

Implementación: `finanzas_core/agenda.py`. El mes se divide en **1–15** y **16–fin de mes**.

| Concepto | Regla |
|---|---|
| Entra | Ingresos fijos del periodo (llegados o no) + ingresos programados + otros ingresos registrados |
| Fijos y programados | Gastos fijos + gastos programados del periodo, por su monto completo |
| Sale de tu bolsa | Lo pagado en efectivo o débito + lo que falta de fijos **que no van a crédito** + programados que no van a crédito |
| Tarjetas | Lo que falta de cada pago de tarjeta del periodo (según su plan) |
| Otros | Gastos en efectivo o débito, pagos a tarjetas y ahorro registrados que no son de un fijo |
| Te queda | Entra − sale de tu bolsa − tarjetas − otros. La segunda quincena **arrastra** lo que quedó de la primera |

### Ocurrencias de fijos

- Una ocurrencia se identifica por **fijo + fecha original**. Pagarla crea un movimiento ligado a esa pareja; varios movimientos = abonos.
- `falta = monto − pagado`. Está **hecha** cuando hay al menos un pago y no falta nada.
- Ajustes de una sola fecha: **aplazar** (nueva fecha, puede cambiar de mes), **otro monto** u **omitir**. "Regresar fecha" borra el ajuste.
- **Pasar a deudas sin fecha:** lo que falta de la ocurrencia se convierte en una deuda sin fecha (o en "me deben" si es un ingreso) y deja de pesar en la quincena; solo cuenta lo que ya se había pagado. "Regresar a la agenda" borra la deuda si aún no tiene abonos.
- **Pagos huérfanos:** si un pago está ligado a una fecha que ya no existe en el calendario del fijo (se cambió el día, o vino de la versión anterior sin fecha), se asigna a la ocurrencia del mismo mes más cercana, prefiriendo las que no tienen pagos propios.

### Pagos de tarjeta en la agenda

- **Con estado de cuenta vigente:** el pago va en su fecha límite (o "ya" si es de pago inmediato). `falta = min(para no generar intereses, max(mínimo que falta, meta del plan − abonos))`. Si ya cubriste la meta del plan, la fila queda **cubierta** y lo que falta para no generar intereses se muestra como **opcional**.
- **Sin estado vigente (estimado):** fecha = día de pago del mes; monto según el plan (mínimo estimado, monto fijo o todo el saldo); cuenta los pagos de los 25 días previos.
- **Corte semanal:** después del estado vigente se agenda el siguiente ciclo. Con plan **fijo** se agenda cada semana hasta liquidar; con mínimo o total solo el siguiente, porque depende de lo que gastes.
- **Aplazado:** la fila se mueve a la nueva fecha y suma intereses + comisión. Al registrar el primer pago se carga ese costo a la tarjeta (categoría *Comisiones e intereses*) para que el saldo cuadre con el banco.
- Los meses pasados no muestran pagos de tarjeta: su historia está en Movimientos.

### Cargos en proceso

En "Actualizar con mi banco", si `límite − saldo − disponible > 0`, la diferencia son cargos que el banco ya descontó del disponible y aún no suma al saldo. Se guardan como `cargos_en_proceso` y **cuentan como deuda**. Ejemplo real (Joy): saldo $17,270, disponible $2,114.46, límite $20,000 → $615.54 en proceso.

## Plan de deudas

Implementación: `finanzas_core/payoff.py`. Simula mes a mes con los saldos de hoy, **sin compras nuevas**:

1. Cada tarjeta genera intereses: `(saldo − MSI pendiente) × tasa / 12 × 1.16`.
2. Se paga el **mínimo de todas** (regla Banxico + mensualidades MSI).
3. Lo que sobra del presupuesto va completo a la tarjeta prioritaria:
   - **Avalancha:** primero la tasa más alta. Minimiza intereses.
   - **Bola de nieve:** primero el saldo más chico. Liquida antes una tarjeta.
4. Una tarjeta se considera liquidada con saldo ≤ $1.

- **Presupuesto sugerido:** suma de mínimos redondeada a la centena + $1,000.
- **No termina:** si después de 24 meses la deuda no bajó respecto a 12 meses antes, o si pasan 30 años.
- **Ejemplo real** (dic 2026: DiDi, NOW Invex, Joy y Uno, $31,692 en total), pagando $3,600 al mes:
  - avalancha: 14 meses y $15,542.57 de intereses;
  - bola de nieve: 14 meses y $16,230.76.

## Deudas sin fecha

Préstamos personales sin intereses. `falta = monto − abonos ya hechos` (los movimientos ligados a la deuda que no están programados). Un abono con fecha futura queda **programado** y aparece en la Agenda.

## Redondeo

`Decimal` en todos los cálculos y redondeo a centavos *half-up* solo al final, como los bancos.
