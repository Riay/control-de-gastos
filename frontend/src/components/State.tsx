import type { ReactNode } from "react";

/** Estados de carga, vacío y error con la misma presentación en toda la app. */
export function State({ kind, children }: { kind: "loading" | "empty" | "error"; children: ReactNode }) {
  return (
    <div className={`state state-${kind}`} role={kind === "error" ? "alert" : "status"} aria-live="polite">
      {children}
    </div>
  );
}
