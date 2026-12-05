import { useState } from "react";

import { useAdjustOccurrence, usePassToDebt, usePayOccurrence, useRecurring } from "../../api/hooks";
import type { Card, Occurrence } from "../../api/types";
import { Field, MedioSelect, MoneyInput } from "../../components/fields";
import { Modal } from "../../components/Modal";
import { addDays, money, shortDate, todayIso, toNumber } from "../../lib/format";

export function PayOccurrenceModal({ occ, cards, onClose }: { occ: Occurrence; cards: Card[]; onClose: () => void }) {
  const pay = usePayOccurrence();
  const recs = useRecurring();
  const ing = occ.tipo === "ingreso";
  const recMedio = recs.data?.find((r) => r.id === occ.recurrente_id)?.medio ?? null;
  const [monto, setMonto] = useState(occ.falta);
  const [fecha, setFecha] = useState(todayIso());
  const [medio, setMedio] = useState<number | null | undefined>(undefined); // undefined = el del fijo
  const parcial = toNumber(monto) > 0 && toNumber(monto) < toNumber(occ.falta);

  const submit = () =>
    pay.mutate(
      {
        id: occ.recurrente_id,
        ocurrencia: occ.original,
        monto,
        fecha,
        ...(medio !== undefined ? { medio } : {}),
      },
      { onSuccess: onClose },
    );

  return (
    <Modal
      title={`${ing ? "Registrar ingreso" : "Pagar"}: ${occ.nombre}`}
      onClose={onClose}
      onSubmit={submit}
      submitLabel={parcial ? "Registrar abono" : ing ? "Registrar" : "Registrar pago"}
      busy={pay.isPending}
      error={pay.error?.message}
    >
      <div className="form-grid">
        <Field label="Monto" hint={`Falta ${money(occ.falta)}${parcial ? " · quedará pendiente el resto" : ""}`}>
          <MoneyInput value={monto} onChange={setMonto} required />
        </Field>
        <Field label="Fecha">
          <input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} required />
        </Field>
        <Field label={ing ? "Llegó a" : "Pagaste con"} wide>
          <MedioSelect cards={cards} value={medio === undefined ? recMedio : medio} onChange={setMedio} credit={!ing} />
        </Field>
      </div>
    </Modal>
  );
}

type Action = "aplazar" | "omitir" | "monto" | "deuda";

export function AdjustModal({ occ, onClose }: { occ: Occurrence; onClose: () => void }) {
  const adjust = useAdjustOccurrence();
  const toDebt = usePassToDebt();
  const ing = occ.tipo === "ingreso";
  const [accion, setAccion] = useState<Action>("aplazar");
  const [fecha, setFecha] = useState(addDays(occ.fecha, 7));
  const [monto, setMonto] = useState(occ.monto);

  const submit = () =>
    accion === "deuda"
      ? toDebt.mutate({ id: occ.recurrente_id, ocurrencia: occ.original }, { onSuccess: onClose })
      : adjust.mutate(
      {
        id: occ.recurrente_id,
        ocurrencia: occ.original,
        accion,
        ...(accion === "aplazar" ? { fecha } : {}),
        ...(accion === "monto" ? { monto } : {}),
      },
      { onSuccess: onClose },
    );

  return (
    <Modal
      title={`${occ.nombre} del ${shortDate(occ.fecha)}`}
      onClose={onClose}
      onSubmit={submit}
      busy={adjust.isPending || toDebt.isPending}
      error={adjust.error?.message ?? toDebt.error?.message}
    >
      <fieldset className="choices">
        <legend className="sr-only">Qué hacer solo con esta fecha</legend>
        {(
          [
            ["aplazar", "Aplazar", "Muévelo a otra fecha; el resto de los pagos no cambia."],
            [
              "deuda",
              ing ? "Pasar a lo que me deben" : "Pasar a deudas sin fecha",
              `Lo que falta (${money(occ.falta)}) sale de esta quincena y queda en Deudas, sin fecha. ${ing ? "Regístralo cuando te paguen." : "Abónale cuando puedas."}`,
            ],
            ["monto", "Otro monto esta vez", "Ej. la colegiatura de diciembre viene con descuento."],
            ["omitir", "No aplica esta vez", "Se quita solo esta fecha (ej. vacaciones)."],
          ] as [Action, string, string][]
        ).map(([v, l, d]) => (
          <label key={v} className="choice">
            <input type="radio" name="accion" checked={accion === v} onChange={() => setAccion(v)} />
            <span>
              <b>{l}</b>
              <small className="mut">{d}</small>
            </span>
          </label>
        ))}
      </fieldset>
      {accion === "aplazar" && (
        <Field label="Nueva fecha">
          <input type="date" value={fecha} min={addDays(occ.fecha, 1)} onChange={(e) => setFecha(e.target.value)} required />
        </Field>
      )}
      {accion === "monto" && (
        <Field label="Monto de esta vez">
          <MoneyInput value={monto} onChange={setMonto} required />
        </Field>
      )}
    </Modal>
  );
}
