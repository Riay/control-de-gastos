import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";

import { useInviteLogin } from "../../api/hooks";

/** Entrada con liga de invitación a la demo: /invitacion/<token>. */
export function InvitePage({ token }: { token: string }) {
  const invite = useInviteLogin();
  const navigate = useNavigate();
  const sent = useRef(false);

  useEffect(() => {
    if (sent.current) return; // StrictMode monta dos veces: un solo intento
    sent.current = true;
    invite.mutate(token, { onSuccess: () => navigate("/", { replace: true }) });
  }, [invite, navigate, token]);

  return (
    <main className="login">
      <div className="login-card" role={invite.isError ? "alert" : "status"} aria-live="polite">
        <h1>Mis Finanzas</h1>
        {invite.isError ? (
          <>
            <p className="err">{invite.error.message}</p>
            <a href="/">Ir a la pantalla de acceso</a>
          </>
        ) : (
          <p>Entrando a la demo…</p>
        )}
      </div>
    </main>
  );
}
