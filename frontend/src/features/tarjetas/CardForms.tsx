import { useState } from "react";

import { useQuery } from "@tanstack/react-query";

import { api } from "../../api/client";
import { useCreateStatement, useCreateSync, useSaveCard } from "../../api/hooks";
import type { Card, Movement, Paginated } from "../../api/types";
import { Field, MoneyInput } from "../../components/fields";
import { Modal } from "../../components/Modal";
import { addDays, money, shortDate, todayIso, toNumber } from "../../lib/format";

const s = (v: string | number | null | undefined) => (v == null ? "" : String(v));
const n = (v: string) => (v === "" ? null : v);

type CardDraft = {
  nombre: string;
  tipo: "credito" | "debito";
  ultimos4: string;
  limite: string;
  saldo_inicial: string;
  tasa_anual: string;
  anualidad: string;
  minimo_pct: string;
  cargo_atraso: string;
  ciclo: "mensual" | "semanal";
  dia_corte: string;
  dia_pago: string;
  corte_ancla: string;
  dias_pago: string;
  plan_modo: "minimo" | "fijo" | "total";
  plan_monto: string;
  activo: boolean;
};

function draftOf(c?: Card): CardDraft {
  return {
    nombre: c?.nombre ?? "",
    tipo: c?.tipo ?? "credito",
    ultimos4: c?.ultimos4 ?? "",
    limite: s(c?.limite),
    saldo_inicial: s(c?.saldo_inicial),
    tasa_anual: s(c?.tasa_anual),
    anualidad: s(c?.anualidad),
    minimo_pct: s(c?.minimo_pct),
    cargo_atraso: s(c?.cargo_atraso),
    ciclo: c?.ciclo ?? "mensual",
    dia_corte: s(c?.dia_corte),
    dia_pago: s(c?.dia_pago),
    corte_ancla: s(c?.corte_ancla),
    dias_pago: s(c?.dias_pago),
    plan_modo: c?.plan_modo ?? "minimo",
    plan_monto: s(c?.plan_monto),
    activo: c?.activo ?? true,
  };
}

export function CardFormModal({ card, onClose }: { card?: Card; onClose: () => void }) {
  const save = useSaveCard();
  const [d, setD] = useState<CardDraft>(draftOf(card));
  const set = <K extends keyof CardDraft>(k: K, v: CardDraft[K]) => setD({ ...d, [k]: v });
  const credit = d.tipo === "credito";
  const weekly = d.ciclo === "semanal";
  const per = weekly ? "a la semana" : "al mes";

  const submit = () => {
    const int = (v: string) => (v === "" ? null : Number(v));
    save.mutate(
      {
        ...(card ? { id: card.id } : {}),
        nombre: d.nombre.trim(),
        tipo: d.tipo,
        ultimos4: d.ultimos4,
        activo: d.activo,
        ...(credit
          ? {
              limite: d.limite || "0",
              saldo_inicial: d.saldo_inicial || "0",
              tasa_anual: d.tasa_anual || "0",
              anualidad: d.anualidad || "0",
              minimo_pct: n(d.minimo_pct),
              cargo_atraso: n(d.cargo_atraso),
              ciclo: d.ciclo,
              dia_corte: weekly ? null : int(d.dia_corte),
              dia_pago: weekly ? null : int(d.dia_pago),
              corte_ancla: weekly ? n(d.corte_ancla) : null,
              dias_pago: weekly ? int(d.dias_pago) : null,
              plan_modo: d.plan_modo,
              plan_monto: d.plan_modo === "fijo" ? n(d.plan_monto) : null,
            }
          : {}),
      },
      { onSuccess: onClose },
    );
  };

  return (
    <Modal
      title={card ? `Editar ${card.nombre}` : "Nueva tarjeta o cuenta"}
      onClose={onClose}
      onSubmit={submit}
      busy={save.isPending}
      error={save.error?.message}
    >
      <div className="form-grid">
        <Field label="Nombre">
          <input value={d.nombre} onChange={(e) => set("nombre", e.target.value)} required maxLength={80} />
        </Field>
        <Field label="Tipo">
          <select value={d.tipo} onChange={(e) => set("tipo", e.target.value as CardDraft["tipo"])} disabled={!!card}>
            <option value="credito">Tarjeta de crédito</option>
            <option value="debito">Débito / cuenta</option>
          </select>
        </Field>
        <Field label="Últimos 4 dígitos">
          <input value={d.ultimos4} inputMode="numeric" pattern="\d{4}" maxLength={4} onChange={(e) => set("ultimos4", e.target.value)} />
        </Field>
        {credit && (
          <>
            <Field label="Límite de crédito">
              <MoneyInput value={d.limite} onChange={(v) => set("limite", v)} />
            </Field>
            <Field label="Tasa anual (%)" hint="Viene en tu estado de cuenta o contrato">
              <input type="number" step="0.01" min="0" value={d.tasa_anual} onChange={(e) => set("tasa_anual", e.target.value)} />
            </Field>
            {!card && (
              <Field label="Deuda hoy" hint="Lo que debes al empezar a usar la app">
                <MoneyInput value={d.saldo_inicial} onChange={(v) => set("saldo_inicial", v)} />
              </Field>
            )}
            <Field label="¿Cada cuándo corta?">
              <select value={d.ciclo} onChange={(e) => set("ciclo", e.target.value as CardDraft["ciclo"])}>
                <option value="mensual">Cada mes</option>
                <option value="semanal">Cada semana (7 días)</option>
              </select>
            </Field>
            {weekly ? (
              <>
                <Field label="Fecha de tu último corte">
                  <input type="date" value={d.corte_ancla} onChange={(e) => set("corte_ancla", e.target.value)} required />
                </Field>
                <Field label="Días para pagar después del corte">
                  <input type="number" min="0" max="31" value={d.dias_pago} onChange={(e) => set("dias_pago", e.target.value)} required />
                </Field>
              </>
            ) : (
              <>
                <Field label="Día de corte">
                  <input type="number" min="1" max="31" value={d.dia_corte} onChange={(e) => set("dia_corte", e.target.value)} />
                </Field>
                <Field label="Día límite de pago">
                  <input type="number" min="1" max="31" value={d.dia_pago} onChange={(e) => set("dia_pago", e.target.value)} />
                </Field>
              </>
            )}
            <Field label="Pago mínimo (% del estado)" hint="Opcional, ej. Uno: 20">
              <input type="number" step="0.01" min="0" max="100" value={d.minimo_pct} onChange={(e) => set("minimo_pct", e.target.value)} />
            </Field>
            <Field label="Cargo por pago tardío" hint="Opcional, se usa al aplazar">
              <MoneyInput value={d.cargo_atraso} onChange={(v) => set("cargo_atraso", v)} />
            </Field>
            <Field label="Anualidad">
              <MoneyInput value={d.anualidad} onChange={(v) => set("anualidad", v)} />
            </Field>
            <fieldset className="wide plan">
              <legend>Plan de pago</legend>
              <div className="form-grid">
                <Field label={`¿Cuánto vas a pagar ${weekly ? "cada semana" : "cada mes"}?`}>
                  <select value={d.plan_modo} onChange={(e) => set("plan_modo", e.target.value as CardDraft["plan_modo"])}>
                    <option value="minimo">El mínimo</option>
                    <option value="fijo">Un monto fijo</option>
                    <option value="total">Todo (para no generar intereses)</option>
                  </select>
                </Field>
                {d.plan_modo === "fijo" && (
                  <Field label={`Monto ${per}`}>
                    <MoneyInput value={d.plan_monto} onChange={(v) => set("plan_monto", v)} required />
                  </Field>
                )}
              </div>
              <small className="mut">
                La agenda usa este plan para proponerte cuánto pagar. Si hay un estado de cuenta vigente, usa sus montos reales.
              </small>
            </fieldset>
          </>
        )}
        {card && (
          <label className="check wide">
            <input type="checkbox" checked={d.activo} onChange={(e) => set("activo", e.target.checked)} />
            Activa (desmárcala si la cancelaste; su historial se conserva)
          </label>
        )}
      </div>
    </Modal>
  );
}

/** Fechas sugeridas del estado vigente según el ciclo de la tarjeta. */
function suggestedDates(c: Card): { corte: string; limite: string } {
  const hoy = todayIso();
  if (c.ciclo === "semanal" && c.corte_ancla) {
    const days = Math.floor((Date.parse(hoy) - Date.parse(c.corte_ancla)) / 864e5);
    const corte = addDays(c.corte_ancla, Math.floor(days / 7) * 7);
    return { corte, limite: addDays(corte, c.dias_pago ?? 0) };
  }
  if (c.dia_corte) {
    const [y, m, dd] = hoy.split("-").map(Number);
    const back = dd! < c.dia_corte ? 1 : 0;
    const corteDate = new Date(y!, m! - 1 - back, Math.min(c.dia_corte, new Date(y!, m! - back, 0).getDate()));
    const corte = todayIso(corteDate);
    let limite = "";
    if (c.dia_pago) {
      const next = c.dia_pago <= c.dia_corte ? 1 : 0;
      const ly = corteDate.getFullYear();
      const lm = corteDate.getMonth() + next;
      limite = todayIso(new Date(ly, lm, Math.min(c.dia_pago, new Date(ly, lm + 1, 0).getDate())));
    }
    return { corte, limite };
  }
  return { corte: "", limite: "" };
}

export function StatementModal({ card, onClose }: { card: Card; onClose: () => void }) {
  const create = useCreateStatement();
  const sug = suggestedDates(card);
  const [f, setF] = useState({
    corte: sug.corte,
    limite_pago: sug.limite,
    saldo: "",
    pagado_previo: "",
    no_intereses: "",
    minimo: "",
    intereses: "",
    comisiones: "",
  });
  const set = (k: keyof typeof f) => (v: string) => setF({ ...f, [k]: v });
  // Pagos ya registrados a esta tarjeta después del corte: se restan solos, no hay que repetirlos.
  const pagos = useQuery({
    queryKey: ["pagos-tras-corte", card.id, f.corte],
    queryFn: () =>
      api<Paginated<Movement>>(`/v1/movimientos/?tipo=pago&destino=${card.id}&despues_de=${f.corte}&limit=100`),
    enabled: /^\d{4}-\d{2}-\d{2}$/.test(f.corte),
  });
  const registrados = (pagos.data?.results ?? []).filter((m) => !m.programado);
  const yaRegistrado = registrados.reduce((a, m) => a + toNumber(m.monto), 0);
  const falta = f.no_intereses
    ? Math.max(0, toNumber(f.no_intereses) - toNumber(f.pagado_previo) - yaRegistrado)
    : null;
  const minPct = card.minimo_pct && f.saldo ? (toNumber(card.minimo_pct) * toNumber(f.saldo)) / 100 : null;

  const submit = () =>
    create.mutate(
      {
        tarjeta: card.id,
        corte: f.corte,
        limite_pago: f.limite_pago,
        saldo: f.saldo,
        pagado_previo: f.pagado_previo || "0",
        no_intereses: f.no_intereses,
        minimo: f.minimo,
        intereses: f.intereses || "0",
        comisiones: f.comisiones || "0",
        origen: "manual",
      },
      { onSuccess: onClose },
    );

  return (
    <Modal
      title={`Estado de cuenta · ${card.nombre}`}
      onClose={onClose}
      onSubmit={submit}
      busy={create.isPending}
      error={create.error?.message}
    >
      <p className="note">Copia los datos del estado de cuenta que ves en la app de tu banco.</p>
      <div className="form-grid">
        <Field label="Fecha de corte">
          <input type="date" value={f.corte} onChange={(e) => set("corte")(e.target.value)} required />
        </Field>
        <Field label="Fecha límite de pago">
          <input type="date" value={f.limite_pago} onChange={(e) => set("limite_pago")(e.target.value)} required />
        </Field>
        <Field label="Saldo al corte">
          <MoneyInput value={f.saldo} onChange={set("saldo")} required />
        </Field>
        <Field label="Pago para no generar intereses">
          <MoneyInput value={f.no_intereses} onChange={set("no_intereses")} required />
        </Field>
        <Field label="Pago mínimo" hint={minPct != null ? `${card.minimo_pct}% del saldo: ${money(minPct)}` : undefined}>
          <MoneyInput value={f.minimo} onChange={set("minimo")} required />
        </Field>
        <Field label="Ya pagado de este estado" hint="Abonos que el banco ya aplicó y no registraste aquí">
          <MoneyInput value={f.pagado_previo} onChange={set("pagado_previo")} placeholder="0" />
        </Field>
        <Field label="Intereses del periodo">
          <MoneyInput value={f.intereses} onChange={set("intereses")} placeholder="0" />
        </Field>
        <Field label="Comisiones">
          <MoneyInput value={f.comisiones} onChange={set("comisiones")} placeholder="0" />
        </Field>
      </div>
      {yaRegistrado > 0 && (
        <p className={toNumber(f.pagado_previo) > 0 ? "warn" : "note"}>
          Ya registraste {money(yaRegistrado)} en pagos a esta tarjeta después del corte (
          {registrados.map((m) => shortDate(m.fecha)).join(", ")}). Se restan solos: en "Ya pagado" pon solo abonos que{" "}
          <b>no</b> hayas registrado aquí.
        </p>
      )}
      {falta != null && (
        <p className="note">
          Te faltará para no generar intereses: <b className="num">{money(falta)}</b>. Debe coincidir con tu banco.
        </p>
      )}
    </Modal>
  );
}

export function SyncModal({ card, onClose }: { card: Card; onClose: () => void }) {
  const create = useCreateSync();
  const [f, setF] = useState({ saldo: "", disponible: "", no_intereses: "", minimo: "" });
  const set = (k: keyof typeof f) => (v: string) => setF({ ...f, [k]: v });
  const enProceso =
    f.saldo && f.disponible && toNumber(card.limite) > 0
      ? toNumber(card.limite) - toNumber(f.saldo) - toNumber(f.disponible)
      : 0;

  const submit = () =>
    create.mutate(
      {
        tarjeta: card.id,
        fecha: todayIso(),
        saldo: f.saldo,
        disponible: n(f.disponible),
        no_intereses: n(f.no_intereses),
        minimo: n(f.minimo),
        cargos_en_proceso: enProceso > 0.005 ? enProceso.toFixed(2) : "0",
      },
      { onSuccess: onClose },
    );

  return (
    <Modal
      title={`Actualizar con mi banco · ${card.nombre}`}
      onClose={onClose}
      onSubmit={submit}
      busy={create.isPending}
      error={create.error?.message}
    >
      <p className="note">Copia lo que muestra hoy la app de tu banco. Corrige lo que no hayas registrado aquí.</p>
      <div className="form-grid">
        <Field label="Saldo actual (lo que debes)">
          <MoneyInput value={f.saldo} onChange={set("saldo")} required />
        </Field>
        <Field label="Disponible">
          <MoneyInput value={f.disponible} onChange={set("disponible")} />
        </Field>
        <Field label="Para no generar intereses" hint="Opcional">
          <MoneyInput value={f.no_intereses} onChange={set("no_intereses")} />
        </Field>
        <Field label="Pago mínimo" hint="Opcional">
          <MoneyInput value={f.minimo} onChange={set("minimo")} />
        </Field>
      </div>
      {enProceso > 0.5 && (
        <p className="note">
          Hay <b className="num">{money(enProceso)}</b> en cargos en proceso (límite − saldo − disponible): todavía no aparecen en
          el saldo, pero ya los gastaste. Se suman a tu deuda.
        </p>
      )}
    </Modal>
  );
}
