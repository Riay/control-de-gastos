import { NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";

import { useHealth, useLogout, useSession } from "./api/hooks";
import { State } from "./components/State";
import { ThemeToggle } from "./components/ThemeToggle";
import { UpdatePrompt } from "./components/UpdatePrompt";
import { AgendaPage } from "./features/agenda/AgendaPage";
import { InvitePage } from "./features/auth/InvitePage";
import { LoginPage } from "./features/auth/LoginPage";
import { DeudasPage } from "./features/deudas/DeudasPage";
import { FijosPage } from "./features/fijos/FijosPage";
import { MovimientosPage } from "./features/movimientos/MovimientosPage";
import { ResumenPage } from "./features/resumen/ResumenPage";
import { TarjetasPage } from "./features/tarjetas/TarjetasPage";

const NAV = [
  ["/", "Resumen"],
  ["/agenda", "Agenda"],
  ["/tarjetas", "Tarjetas"],
  ["/fijos", "Fijos"],
  ["/deudas", "Deudas"],
  ["/movimientos", "Movimientos"],
] as const;

const accessEnd = (iso: string) =>
  new Date(iso).toLocaleString("es-MX", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

export default function App() {
  const session = useSession();
  const health = useHealth();
  const logout = useLogout();
  const { pathname } = useLocation();

  const inviteToken = pathname.match(/^\/invitacion\/([\w-]+)$/)?.[1];
  if (inviteToken) return <InvitePage token={inviteToken} />;
  if (session.isPending) return <State kind="loading">Cargando…</State>;
  if (session.isError)
    return (
      <State kind="error">
        <p>No se pudo conectar con el servidor.</p>
        <p>Si entras con PIN por correo, tu acceso pudo vencer. Si no, revisa que el servidor esté encendido.</p>
        <button type="button" className="pri" onClick={() => window.location.reload()}>
          Volver a entrar
        </button>
      </State>
    );
  if (!session.data.authenticated) return <LoginPage />;

  return (
    <div className="shell">
      {session.data.demo && (
        <p className="demo-bar" role="note">
          Demo con datos ficticios · los cambios se borran cada noche
          {session.data.demo.expira && ` · tu acceso vence ${accessEnd(session.data.demo.expira)}`}
        </p>
      )}
      <header className="band">
        <div className="band-in">
          <span className="brand">Mis Finanzas</span>
          <nav aria-label="Secciones">
            {NAV.map(([to, label]) => (
              <NavLink key={to} to={to} end={to === "/"}>
                {label}
              </NavLink>
            ))}
          </nav>
          <ThemeToggle />
          <button className="ghost on-band" onClick={() => logout.mutate()}>
            Salir
          </button>
        </div>
      </header>
      <main className="page">
        <Routes>
          <Route path="/" element={<ResumenPage />} />
          <Route path="/agenda" element={<AgendaPage />} />
          <Route path="/tarjetas" element={<TarjetasPage />} />
          <Route path="/fijos" element={<FijosPage />} />
          <Route path="/deudas" element={<DeudasPage />} />
          <Route path="/movimientos" element={<MovimientosPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <footer className="foot">v{health.data?.version ?? "—"}</footer>
      <UpdatePrompt />
    </div>
  );
}
