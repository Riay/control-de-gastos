import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./client";
import type {
  Agenda,
  BankSyncInput,
  Card,
  Category,
  Debt,
  DeferralQuote,
  Health,
  MonthSummary,
  Movement,
  Paginated,
  PayoffPlan,
  Recurring,
  Session,
  StatementInput,
  Strategy,
} from "./types";

export const keys = {
  session: ["session"] as const,
  health: ["health"] as const,
  cards: ["cards"] as const,
  categories: ["categories"] as const,
  summary: (mes: string) => ["summary", mes] as const,
  movements: (mes: string) => ["movements", mes] as const,
  agenda: (mes: string) => ["agenda", mes] as const,
  recurring: ["recurring"] as const,
  debts: ["debts"] as const,
  payoff: (monto: string, est: Strategy) => ["payoff", monto, est] as const,
};

export const useSession = () => useQuery({ queryKey: keys.session, queryFn: () => api<Session>("/auth/session/") });
export const useHealth = () => useQuery({ queryKey: keys.health, queryFn: () => api<Health>("/health/"), staleTime: Infinity });
export const useCards = () => useQuery({ queryKey: keys.cards, queryFn: () => api<Card[]>("/v1/tarjetas/") });
export const useCategories = () =>
  useQuery({ queryKey: keys.categories, queryFn: () => api<Category[]>("/v1/categorias/"), staleTime: 5 * 60_000 });
export const useSummary = (mes: string) =>
  useQuery({ queryKey: keys.summary(mes), queryFn: () => api<MonthSummary>(`/v1/resumen/?mes=${mes}`) });
export const useMovements = (mes: string) =>
  useQuery({
    queryKey: keys.movements(mes),
    queryFn: () => api<Paginated<Movement>>(`/v1/movimientos/?mes=${mes}&limit=500`),
  });

export const useAgenda = (mes: string) =>
  useQuery({ queryKey: keys.agenda(mes), queryFn: () => api<Agenda>(`/v1/agenda/?mes=${mes}`) });
export const useRecurring = () => useQuery({ queryKey: keys.recurring, queryFn: () => api<Recurring[]>("/v1/fijos/") });

/**
 * Mutación que, al terminar, refresca todo lo que se muestra. Un pago toca agenda, tarjetas,
 * resumen y movimientos a la vez; para un solo usuario es más simple y seguro refrescar todo.
 */
function useWrite<TVars, TOut = unknown>(fn: (v: TVars) => Promise<TOut>) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => qc.invalidateQueries({ predicate: (q) => q.queryKey[0] !== "session" && q.queryKey[0] !== "health" }),
  });
}

export const useDebts = () => useQuery({ queryKey: keys.debts, queryFn: () => api<Debt[]>("/v1/deudas/") });
export const usePayoffPlan = (monto: string, estrategia: Strategy) =>
  useQuery({
    queryKey: keys.payoff(monto, estrategia),
    queryFn: () =>
      api<PayoffPlan>(`/v1/plan-deudas/?estrategia=${estrategia}${monto ? `&monto=${encodeURIComponent(monto)}` : ""}`),
    placeholderData: (prev) => prev,
  });
export const useSaveDebt = () =>
  useWrite((v: Partial<Debt>) =>
    v.id
      ? api<Debt>(`/v1/deudas/${v.id}/`, { method: "PATCH", json: v })
      : api<Debt>("/v1/deudas/", { method: "POST", json: v }),
  );
export const useDeleteDebt = () => useWrite((id: number) => api<void>(`/v1/deudas/${id}/`, { method: "DELETE" }));

export const usePayOccurrence = () =>
  useWrite((v: { id: number; ocurrencia: string; monto?: string; fecha?: string; medio?: number | null }) => {
    const { id, ...body } = v;
    return api<Movement>(`/v1/fijos/${id}/pagar/`, { method: "POST", json: body });
  });

export const useAdjustOccurrence = () =>
  useWrite(
    (v: { id: number; ocurrencia: string; accion: "aplazar" | "omitir" | "monto" | "restaurar"; fecha?: string; monto?: string }) => {
      const { id, ...body } = v;
      return api<Recurring>(`/v1/fijos/${id}/ajustar/`, { method: "POST", json: body });
    },
  );

export const usePassToDebt = () =>
  useWrite((v: { id: number; ocurrencia: string }) =>
    api<Debt>(`/v1/fijos/${v.id}/pasar-a-deuda/`, { method: "POST", json: { ocurrencia: v.ocurrencia } }),
  );

export const useSaveRecurring = () =>
  useWrite((v: Partial<Recurring>) =>
    v.id
      ? api<Recurring>(`/v1/fijos/${v.id}/`, { method: "PATCH", json: v })
      : api<Recurring>("/v1/fijos/", { method: "POST", json: v }),
  );
export const useDeleteRecurring = () => useWrite((id: number) => api<void>(`/v1/fijos/${id}/`, { method: "DELETE" }));

/** Guarda un movimiento. Refresca agenda, resumen, tarjetas y movimientos. */
export const useCreateMovement = () =>
  useWrite((body: NewMovement) => api<Movement>("/v1/movimientos/", { method: "POST", json: body }));
export const useDeleteMovement = () =>
  useWrite((m: Movement) => api<void>(`/v1/movimientos/${m.id}/`, { method: "DELETE" }));

export const usePatchMovement = () =>
  useWrite((v: { id: number } & Partial<Movement>) => {
    const { id, ...body } = v;
    return api<Movement>(`/v1/movimientos/${id}/`, { method: "PATCH", json: body });
  });
export const useDeleteMovementById = () =>
  useWrite((id: number) => api<void>(`/v1/movimientos/${id}/`, { method: "DELETE" }));

export const useSaveCard = () =>
  useWrite((v: Partial<Card>) => {
    const { estado: _estado, ...body } = v;
    return v.id
      ? api<Card>(`/v1/tarjetas/${v.id}/`, { method: "PATCH", json: body })
      : api<Card>("/v1/tarjetas/", { method: "POST", json: body });
  });

export const useCreateStatement = () =>
  useWrite((v: StatementInput) => api<unknown>("/v1/estados/", { method: "POST", json: v }));
export const useCreateSync = () =>
  useWrite((v: BankSyncInput) => api<unknown>("/v1/sincronizaciones/", { method: "POST", json: v }));

export const useDefer = () =>
  useWrite((v: { id: number; fecha_original: string; nueva_fecha: string; intereses: string; comision: string }) => {
    const { id, ...body } = v;
    return api<unknown>(`/v1/tarjetas/${id}/aplazamiento/`, { method: "PUT", json: body });
  });
export const useUndefer = () =>
  useWrite((id: number) => api<void>(`/v1/tarjetas/${id}/aplazamiento/`, { method: "DELETE" }));

export const quoteDeferral = (id: number, original: string, nueva: string) =>
  api<DeferralQuote>(`/v1/tarjetas/${id}/cotizar-aplazamiento/?fecha_original=${original}&nueva_fecha=${nueva}`);

export type NewMovement = Omit<Movement, "id" | "categoria_nombre" | "medio_nombre">;

export function useLogin() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { username: string; password: string }) =>
      api<Session>("/auth/login/", { method: "POST", json: body }),
    onSuccess: (s) => qc.setQueryData(keys.session, s),
  });
}

export function useInviteLogin() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (token: string) => api<Session>("/auth/invitacion/", { method: "POST", json: { token } }),
    onSuccess: (s) => qc.setQueryData(keys.session, s),
  });
}

export function useLogout() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api<void>("/auth/logout/", { method: "POST" }),
    onSuccess: () => qc.clear(),
  });
}
