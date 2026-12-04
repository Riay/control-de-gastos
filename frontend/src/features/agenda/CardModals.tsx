import { useEffect, useState } from "react";

import { quoteDeferral, useCreateMovement, useDefer } from "../../api/hooks";
import type { Card, CardPayment } from "../../api/types";
import { Field, MedioSelect, MoneyInput } from "../../components/fields";
import { Modal } from "../../components/Modal";
import { addDays, money, shortDate, todayIso, toNumber } from "../../lib/format";

export function CardPayModal({ item, cards, onClose }: { item: CardPayment; cards: Card[]; onClose: () => void }) {
  const create = useCreateMovement();
  const card = cards.find((c) => c.id === item.tarjeta_id);
  const e = card?.estado;
  const [monto, setMonto] = useState(toNumber(item.falta) > 0 ? item.falta : item.opcional);
  const [fecha, setFecha] = useState(todayIso());
  const [medio, setMedio] = useState<number | null>(cards.find((c) => c.tipo === "debito")?.id ?? null);

  const presets: [string, string][] = toNumber(item.falta) > 0 ? [["Lo que pide la agenda", item.falta]] : [];
  if (e && toNumber(e.minimo) > 0 && e.minimo !== item.falta) presets.push(["Mínimo", e.minimo]);
  if (e && toNumber(e.para_no_intereses) > 0 && e.para_no_intereses !== item.falta)
    presets.push(["Para no generar intereses", e.para_no_intereses]);

  const submit = () =>
    create.mutate(
      {
        fecha,
        tipo: "pago",
        monto,
        categoria: null,
        medio,
        destino: item.tarjeta_id,
        meses: 1,
        nota: `Pago ${item.nombre}`,
        programado: false,
      },
      { onSuccess: onClose },
    );

  return (
    <Modal
      title={`Pagar ${item.nombre}`}
      onClose={onClose}
      onSubmit={submit}
      submitLabel="Registrar pago"
      busy={create.isPending}
      error={create.error?.message}
    >
      <div className="presets" role="group" aria-label="Montos sugeridos">
        {presets.map(([l, v]) => (
          <button type="button" key={l} className={`sm ${monto === v ? "pri" : "ghost"}`} onClick={() => setMonto(v)}>
            {l} <span className="num">{money(v)}</span>
          </button>
        ))}
      </div>
      <div className="form-grid">
        <Field label="Monto">
          <MoneyInput value={monto} onChange={setMonto} required />
        </Field>
        <Field label="Fecha">
          <input type="date" value={fecha} onChange={(ev) => setFecha(ev.target.value)} required />
        </Field>
        <Field label="Pagaste desde" wide>
          <MedioSelect cards={cards} value={medio} onChange={setMedio} credit={false} />
        </Field>
      </div>
      {toNumber(item.costo_aplazar) > 0 && (
        <p className="note">Al registrar el pago se carga a la tarjeta el costo estimado de aplazar ({money(item.costo_aplazar)}).</p>
      )}
    </Modal>
  );
}

export function DeferCardModal({ item, card, onClose }: { item: CardPayment; card?: Card; onClose: () => void }) {
  const defer = useDefer();
  const [fecha, setFecha] = useState(addDays(item.fecha, card?.ciclo === "semanal" ? 7 : 14));
  const [intereses, setIntereses] = useState("");
  const [comision, setComision] = useState("");
  const [late, setLate] = useState(false);
  const [quoteErr, setQuoteErr] = useState<string | null>(null);

  // Cotiza en el servidor (mismas reglas que el motor) cada vez que cambia la fecha.
  useEffect(() => {
    if (fecha <= item.clave) return;
    let alive = true;
    quoteDeferral(item.tarjeta_id, item.clave, fecha)
      .then((q) => {
        if (!alive) return;
        setIntereses(q.intereses);
        setComision(q.comision);
        setLate(q.minimo_vence_antes);
        setQuoteErr(null);
      })
      .catch((err: Error) => alive && setQuoteErr(err.message));
    return () => {
      alive = false;
    };
  }, [fecha, item.clave, item.tarjeta_id]);

  const costo = toNumber(intereses) + toNumber(comision);
  const submit = () =>
    defer.mutate(
      { id: item.tarjeta_id, fecha_original: item.clave, nueva_fecha: fecha, intereses: intereses || "0", comision: comision || "0" },
      { onSuccess: onClose },
    );

  return (
    <Modal
      title={`Aplazar pago de ${item.nombre}`}
      onClose={onClose}
      onSubmit={submit}
      submitLabel="Aplazar"
      busy={defer.isPending}
      error={defer.error?.message ?? quoteErr}
    >
      <div className="form-grid">
        <Field label="Nueva fecha" hint={`Fecha original: ${shortDate(item.fecha)}`}>
          <input type="date" value={fecha} min={addDays(item.clave, 1)} onChange={(e) => setFecha(e.target.value)} required />
        </Field>
        <Field label="Intereses estimados" hint={card?.ciclo === "semanal" ? "Una semana, con IVA" : "Un mes, con IVA"}>
          <MoneyInput value={intereses} onChange={setIntereses} />
        </Field>
        <Field label="Comisión por pago tardío" hint="Edítala si tu banco cobra otra">
          <MoneyInput value={comision} onChange={setComision} />
        </Field>
      </div>
      <p className="note">
        Aplazar cuesta <b className="red num">{money(costo)}</b>; pagarás{" "}
        <b className="num">{money(toNumber(item.falta) + costo)}</b> el {shortDate(fecha)}.
      </p>
      {late && (
        <p className="warn" role="note">
          El mínimo vence antes de esa fecha: además del cargo por atraso, el banco lo reporta en tu historial de crédito. Si
          puedes, cubre al menos el mínimo a tiempo.
        </p>
      )}
    </Modal>
  );
}
