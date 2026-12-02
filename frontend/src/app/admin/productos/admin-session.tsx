"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { catalogRequest, CatalogError, messageOf, type AdminAccess } from "./api";
import styles from "./products.module.css";

export function AdminSession({ children }: {
  children: (access: AdminAccess, logout: () => void) => ReactNode;
}) {
  const [access, setAccess] = useState<AdminAccess>();
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    const expire = () => {
      setError("Tu sesión terminó. Vuelve a iniciar sesión.");
      setAccess(undefined);
    };
    window.addEventListener("kiki-session-ended", expire);
    catalogRequest<AdminAccess>("auth/session", { signal: controller.signal })
      .then((result) => { if (!controller.signal.aborted) setAccess(result); })
      .catch((failure) => {
        if (!controller.signal.aborted && !(failure instanceof CatalogError && failure.status === 401)) {
          setError(messageOf(failure));
        }
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => {
      controller.abort();
      window.removeEventListener("kiki-session-ended", expire);
    };
  }, []);

  async function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const fields = new FormData(form);
    setBusy(true);
    setError("");
    try {
      const session = await catalogRequest<AdminAccess>("auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: fields.get("username"), password: fields.get("password") }),
      });
      form.reset();
      setAccess(session);
    } catch (failure) {
      setError(messageOf(failure));
    } finally {
      setBusy(false);
    }
  }

  async function logout() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await catalogRequest<void>("auth/logout", { method: "POST" });
      setAccess(undefined);
    } catch (failure) {
      setError(messageOf(failure));
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <main className={styles.main}><p role="status">Cargando sesión…</p></main>;
  if (access) return <>
    {error && <p role="alert" className={styles.error}>{error}</p>}
    {children(access, logout)}
  </>;

  return <main className={`${styles.main} ${styles.login}`}>
    <h1>Kiki Sushi</h1>
    <p>Administración · Santa Rosa</p>
    <form className={styles.card} onSubmit={login}>
      <h2>Iniciar sesión</h2>
      {error && <p role="alert" className={styles.error}>{error}</p>}
      <fieldset disabled={busy} className={styles.fields}>
        <label>Usuario<input name="username" required autoComplete="username" maxLength={50} /></label>
        <label>Contraseña<input type="password" name="password" required autoComplete="current-password" maxLength={256} /></label>
      </fieldset>
      <button className={styles.primary} disabled={busy}>{busy ? "Entrando…" : "Entrar"}</button>
    </form>
  </main>;
}
