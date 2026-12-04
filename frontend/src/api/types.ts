/** Contratos de la API v1. Los montos llegan como string decimal para no perder centavos. */

export type Money = string;
export type IsoDate = string;

export type Session = { authenticated: boolean; username: string | null };
export type Health = { status: string; db: string; version: string };

export type CardStatus = {
  saldo: Money;
  revolvente: Money;
  msi_mensual: Money;
  msi_pendiente: Money;
  interes_mensual: Money;
  minimo: Money;
  para_no_intereses: Money;
  minimo_estado: Money;
  no_intereses_estado: Money;
  abonado_estado: Money;
  estado_vigente: boolean;
  fecha_limite: IsoDate | null;
  cargos_desde_corte: Money;
  abonos_desde_corte: Money;
  uso: string;
  disponible: Money;
  costo_mensual: Money;
};

export type Card = {
  id: number;
  nombre: string;
  tipo: "credito" | "debito";
  ultimos4: string;
  activo: boolean;
  limite: Money;
  saldo_inicial: Money;
  tasa_anual: string;
  anualidad: Money;
  minimo_pct: string | null;
  cargo_atraso: Money | null;
  ciclo: "mensual" | "semanal";
  dia_corte: number | null;
  dia_pago: number | null;
  corte_ancla: IsoDate | null;
  dias_pago: number | null;
  plan_modo: "minimo" | "fijo" | "total";
  plan_monto: Money | null;
  estado: CardStatus | null;
};

export type MovementKind = "gasto" | "ingreso" | "pago" | "ahorro";

export type Movement = {
  id: number;
  fecha: IsoDate;
  tipo: MovementKind;
  monto: Money;
  categoria: number | null;
  categoria_nombre: string | null;
  medio: number | null;
  medio_nombre: string;
  destino: number | null;
  meses: number;
  nota: string;
  programado: boolean;
};

export type Category = { id: number; nombre: string; tipo: "gasto" | "ingreso"; presupuesto_mensual: Money | null };

export type Paginated<T> = { count: number; next: string | null; previous: string | null; results: T[] };

export type MonthSummary = {
  mes: string;
  ingresos: Money;
  gastos: Money;
  gastos_efectivo: Money;
  gastos_credito: Money;
  pagos_tarjetas: Money;
  ahorro: Money;
  disponible: Money;
  por_categoria: Record<string, Money>;
};
