import { NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";

import { useHealth, useLogout, useSession } from "./api/hooks";
import { IconCalendar, IconCard, IconDebt, IconHome, IconList, IconLogout, IconRepeat } from "./components/Icons";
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
  ["/", "Resumen", IconHome],
  ["/agenda", "Agenda", IconCalendar],
  ["/tarjetas", "Tarjetas", IconCard],
  ["/fijos", "Fijos", IconRepeat],
  ["/deudas", "Deudas", IconDebt],
  ["/movimientos", "Movimientos", IconList],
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
      <aside className="rail">
        <span className="logo" aria-hidden="true">
          MF
        </span>
        <nav aria-label="Secciones">
          {NAV.map(([to, label, Icon]) => (
            <NavLink key={to} to={to} end={to === "/"} aria-label={label}>
              <Icon />
              <span className="tip">{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="bottom">
          <button type="button" aria-label="Salir" onClick={() => logout.mutate()}>
            <IconLogout />
            <span className="tip">Salir</span>
          </button>
        </div>
      </aside>
      <div className="main">
        <div className="topbar">
          <ThemeToggle />
          <span className="who">
            <span className="avatar" aria-hidden="true">
              {(session.data.username ?? "?").slice(0, 1)}
            </span>
            <span>{session.data.username}</span>
          </span>
          <button type="button" className="icon-btn show-sm" aria-label="Salir" onClick={() => logout.mutate()}>
            <IconLogout />
          </button>
        </div>
      <main className="page">
        {session.data.demo && (
          <p className="demo-bar" role="note">
            Demo con datos ficticios · los cambios se borran cada noche
            {session.data.demo.expira && ` · tu acceso vence ${accessEnd(session.data.demo.expira)}`}
          </p>
        )}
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
      </div>
      <UpdatePrompt />
    </div>
  );
}
