/** Contratos de la API v1. Los montos llegan como string decimal para no perder centavos. */

export type Money = string;
export type IsoDate = string;

export type Session = {
  authenticated: boolean;
  username: string | null;
  /** Solo en la instancia de demostración: credenciales públicas para entrar. */
  demo?: { username: string; password: string };
};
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
  vencido: boolean;
  fecha_limite: IsoDate | null;
  corte: IsoDate | null;
  inmediato: boolean;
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
  deuda?: number | null;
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

export type Occurrence = {
  recurrente_id: number;
  nombre: string;
  tipo: "gasto" | "ingreso";
  original: IsoDate;
  fecha: IsoDate;
  numero: number;
  total: number | null;
  monto: Money;
  pagado: Money;
  pagado_efectivo: Money;
  con_credito: boolean;
  movimientos: number[];
  falta: Money;
  hecho: boolean;
  parcial: boolean;
  aplazada: boolean;
  en_deuda: boolean;
  deuda_id: number | null;
};

export type CardPayment = {
  tarjeta_id: number;
  nombre: string;
  clave: IsoDate;
  fecha: IsoDate;
  real: boolean;
  monto: Money;
  pagado: Money;
  falta: Money;
  hecho: boolean;
  vencido: boolean;
  futuro: boolean;
  semanal: boolean;
  aplazado_de: IsoDate | null;
  costo_aplazar: Money;
  opcional: Money;
};

export type PlainMovement = {
  id: number;
  fecha: IsoDate;
  tipo: MovementKind;
  monto: Money;
  nota: string;
  con_credito: boolean;
  programado: boolean;
};

export type Fortnight = {
  desde: IsoDate;
  hasta: IsoDate;
  ocurrencias: Occurrence[];
  programados: PlainMovement[];
  tarjetas: CardPayment[];
  entra: Money;
  fijos: Money;
  fijos_efectivo: Money;
  pagado: Money;
  tarjetas_pendiente: Money;
  otros: Money;
  arrastre: Money;
  queda: Money;
};

export type Agenda = { mes: string; quincenas: [Fortnight, Fortnight] };

export type Frequency = "unica" | "semanal" | "catorcenal" | "quincenal" | "mensual" | "bimestral" | "anual";

export type Recurring = {
  id: number;
  nombre: string;
  tipo: "gasto" | "ingreso";
  monto: Money;
  frecuencia: Frequency;
  dia: number | null;
  dia2: number | null;
  desde: IsoDate | null;
  fecha_unica: IsoDate | null;
  num_pagos: number | null;
  categoria: number | null;
  medio: number | null;
  activo: boolean;
};

export type DeferralQuote = {
  intereses: Money;
  comision: Money;
  total_costo: Money;
  total_a_pagar: Money;
  minimo_vence_antes: boolean;
};

export type StatementInput = {
  tarjeta: number;
  corte: IsoDate;
  limite_pago: IsoDate;
  saldo: string;
  pagado_previo: string;
  no_intereses: string;
  minimo: string;
  intereses: string;
  comisiones: string;
  origen: "manual";
};

export type BankSyncInput = {
  tarjeta: number;
  fecha: IsoDate;
  saldo: string;
  disponible: string | null;
  no_intereses: string | null;
  minimo: string | null;
  cargos_en_proceso: string;
};

export type Strategy = "avalancha" | "bola_de_nieve";

export type PayoffResult = {
  estrategia: Strategy;
  presupuesto: Money;
  meses: number;
  intereses: Money;
  termina: boolean;
  falta_para_minimos: boolean;
  orden: { nombre: string; mes: number }[];
  serie: Money[];
};

export type PayoffPlan = {
  deudas: { nombre: string; saldo: Money; tasa_anual: string }[];
  minimos: Money;
  sugerido: Money;
  presupuesto: Money;
  estrategia: Strategy;
  resultados: Record<Strategy, PayoffResult>;
};

export type Debt = {
  id: number;
  nombre: string;
  tipo: "debo" | "me_deben";
  monto: Money;
  nota: string;
  abonado: Money;
  falta: Money;
};
