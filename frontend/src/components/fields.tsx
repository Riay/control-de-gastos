import type { ReactNode } from "react";

import type { Card } from "../api/types";

type Base = { label: string; hint?: ReactNode; wide?: boolean };

export function Field({ label, hint, wide, children }: Base & { children: ReactNode }) {
  return (
    <label className={wide ? "wide" : undefined}>
      {label}
      {children}
      {hint && <small className="mut">{hint}</small>}
    </label>
  );
}

export function MoneyInput({
  value,
  onChange,
  required,
  placeholder,
}: {
  value: string;
  onChange: (v: string) => void;
  required?: boolean;
  placeholder?: string;
}) {
  return (
    <input
      type="number"
      inputMode="decimal"
      step="0.01"
      min="0"
      value={value}
      placeholder={placeholder}
      required={required}
      onChange={(e) => onChange(e.target.value)}
    />
  );
}

/** Selector de medio de pago: efectivo + cuentas (+ tarjetas de crédito si se permite). */
export function MedioSelect({
  cards,
  value,
  onChange,
  credit = true,
}: {
  cards: Card[];
  value: number | null;
  onChange: (v: number | null) => void;
  credit?: boolean;
}) {
  return (
    <select value={value ?? ""} onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}>
      <option value="">Efectivo</option>
      {cards
        .filter((c) => c.activo && (credit || c.tipo === "debito"))
        .map((c) => (
          <option key={c.id} value={c.id}>
            {c.nombre}
            {c.tipo === "credito" ? " (crédito)" : ""}
          </option>
        ))}
    </select>
  );
}
