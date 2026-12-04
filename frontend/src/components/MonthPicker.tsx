import { monthLabel, shiftMonth } from "../lib/format";

export function MonthPicker({ mes, onChange }: { mes: string; onChange: (m: string) => void }) {
  return (
    <div className="month" role="group" aria-label="Mes">
      <button className="ghost sm" aria-label="Mes anterior" onClick={() => onChange(shiftMonth(mes, -1))}>
        ←
      </button>
      <span className="month-label">{monthLabel(mes)}</span>
      <button className="ghost sm" aria-label="Mes siguiente" onClick={() => onChange(shiftMonth(mes, 1))}>
        →
      </button>
    </div>
  );
}
