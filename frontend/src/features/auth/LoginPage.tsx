import { type FormEvent, useState } from "react";

import { useLogin, useSession } from "../../api/hooks";

export function LoginPage() {
  const login = useLogin();
  const demo = useSession().data?.demo;
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  const submit = (e: FormEvent) => {
    e.preventDefault();
    login.mutate({ username, password });
  };

  return (
    <main className="login">
      <form className="login-card" onSubmit={submit} noValidate>
        <h1>Mis Finanzas</h1>
        {demo && (
          <p className="demo-note">
            Esta demo es privada. Entra con la liga de invitación que te compartieron; si ya venció, pide una nueva.
          </p>
        )}
        <label>
          Usuario
          <input autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} required />
        </label>
        <label>
          Contraseña
          <input
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        {login.isError && (
          <p className="err" role="alert">
            {login.error.message}
          </p>
        )}
        <button className="pri" disabled={login.isPending || !username || !password}>
          {login.isPending ? "Entrando…" : "Entrar"}
        </button>
      </form>
    </main>
  );
}
