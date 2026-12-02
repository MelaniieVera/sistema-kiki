"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { AdminSession } from "../productos/admin-session";
import { catalogRequest, messageOf } from "../productos/api";
import styles from "../productos/products.module.css";

const roles = [
  ["manager", "Gerente"],
  ["supervisor", "Supervisor"],
  ["cashier", "Cajero"],
  ["waiter", "Mesero"],
  ["kitchen", "Cocina"],
  ["bartender", "Barra"],
  ["inventory", "Inventario"],
];

function RegistrationForm() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const fields = Object.fromEntries(new FormData(form));
    const { confirmation, ...data } = fields;
    setError("");
    setSaved("");
    if (data.password !== confirmation) {
      setError("Las contraseñas deben coincidir.");
      return;
    }
    setBusy(true);
    try {
      const result = await catalogRequest<{ username: string }>("auth/users", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      form.reset();
      setSaved(`Cuenta creada para ${result.username}.`);
    } catch (failure) {
      setError(messageOf(failure));
    } finally {
      setBusy(false);
    }
  }

  return <form className={styles.card} onSubmit={submit}>
    {saved && <p role="status" className={styles.notice}>{saved}</p>}
    {error && <p role="alert" className={styles.error}>{error}</p>}
    <fieldset className={styles.fields} disabled={busy}>
      <label>Nombres<input name="first_name" required maxLength={50} /></label>
      <label>Apellidos<input name="last_name" required maxLength={100} /></label>
      <label>Usuario<input name="username" required minLength={3} maxLength={50} autoComplete="off" pattern={String.raw`[a-zA-Z0-9_.\-]{3,50}`} /></label>
      <label>Rol
        <select name="role" required defaultValue="">
          <option value="" disabled>Seleccionar rol</option>
          {roles.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
        </select>
      </label>
      <label>Contraseña (mínimo 15 caracteres)<input name="password" type="password" required minLength={15} maxLength={256} autoComplete="new-password" /></label>
      <label>Confirmar contraseña<input name="confirmation" type="password" required minLength={15} maxLength={256} autoComplete="new-password" /></label>
    </fieldset>
    <button className={styles.primary} disabled={busy}>{busy ? "Guardando…" : "Crear cuenta"}</button>
  </form>;
}

export default function UsersPage() {
  return <AdminSession>{(access, logout) => <main className={styles.main}>
    <div className={styles.heading}>
      <Link href="/admin/productos">Volver al catálogo</Link>
      <button onClick={logout}>Cerrar sesión</button>
    </div>
    <h1>Registrar usuario</h1>
    <p>Kiki Sushi · Santa Rosa</p>
    {access.can_register ? <RegistrationForm /> :
      <p role="alert">Tu cuenta no tiene permiso para registrar usuarios.</p>}
  </main>}</AdminSession>;
}
