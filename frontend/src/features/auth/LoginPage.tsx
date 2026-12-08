import { type FormEvent, useState } from "react";

import { useLogin, useSession } from "../../api/hooks";

export function LoginPage() {
  const login = useLogin();
  const demo = useSession().data?.demo;
  const [username, setUsername] = useState(demo?.username ?? "");
  const [password, setPassword] = useState(demo?.password ?? "");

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
            Demo con datos ficticios. Entra con usuario <strong>{demo.username}</strong> y contraseña{" "}
            <strong>{demo.password}</strong>. Puedes capturar y borrar: todo se restaura cada noche.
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
