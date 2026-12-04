import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./client";
import type { Card, Category, Health, MonthSummary, Movement, Paginated, Session } from "./types";

export const keys = {
  session: ["session"] as const,
  health: ["health"] as const,
  cards: ["cards"] as const,
  categories: ["categories"] as const,
  summary: (mes: string) => ["summary", mes] as const,
  movements: (mes: string) => ["movements", mes] as const,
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

export function useLogin() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { username: string; password: string }) =>
      api<Session>("/auth/login/", { method: "POST", json: body }),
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

export type NewMovement = Omit<Movement, "id" | "categoria_nombre" | "medio_nombre">;

/** Guarda un movimiento y refresca todo lo que depende de él (resumen, tarjetas, lista). */
export function useCreateMovement() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: NewMovement) => api<Movement>("/v1/movimientos/", { method: "POST", json: body }),
    onSuccess: (m) => {
      const mes = m.fecha.slice(0, 7);
      void qc.invalidateQueries({ queryKey: keys.movements(mes) });
      void qc.invalidateQueries({ queryKey: keys.summary(mes) });
      void qc.invalidateQueries({ queryKey: keys.cards });
    },
  });
}

export function useDeleteMovement() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (m: Movement) => api<void>(`/v1/movimientos/${m.id}/`, { method: "DELETE" }),
    onSuccess: (_r, m) => {
      const mes = m.fecha.slice(0, 7);
      void qc.invalidateQueries({ queryKey: keys.movements(mes) });
      void qc.invalidateQueries({ queryKey: keys.summary(mes) });
      void qc.invalidateQueries({ queryKey: keys.cards });
    },
  });
}
