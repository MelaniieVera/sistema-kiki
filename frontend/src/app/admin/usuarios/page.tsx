"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { AdminSession } from "../productos/admin-session";
import { catalogRequest, messageOf, type AdminAccess, type GroupDirectory } from "../productos/api";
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

function RegistrationForm({ access }: { access: AdminAccess }) {
  const [directory, setDirectory] = useState<GroupDirectory>();
  const [directoryError, setDirectoryError] = useState("");
  useEffect(() => {
    if (!access.is_group_admin) return;
    const controller = new AbortController();
    catalogRequest<GroupDirectory>("group/branches", { signal: controller.signal })
      .then(setDirectory)
      .catch((error) => { if (!controller.signal.aborted) setDirectoryError(messageOf(error)); });
    return () => controller.abort();
  }, [access.is_group_admin]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const fields = Object.fromEntries(new FormData(form));
    const { confirmation, ...data } = fields;
    if (!access.is_group_admin && access.branch_id) data.branch_id = access.branch_id;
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
    {directoryError && <p role="alert">{directoryError}</p>}
    {saved && <p role="status" className={styles.notice}>{saved}</p>}
    {error && <p role="alert" className={styles.error}>{error}</p>}
    <fieldset className={styles.fields} disabled={busy}>
      <label>Nombres<input name="first_name" required maxLength={50} /></label>
      <label>Apellidos<input name="last_name" required maxLength={100} /></label>
      <label>Usuario<input name="username" required minLength={3} maxLength={50} autoComplete="off" pattern={String.raw`[a-zA-Z0-9_.\-]{3,50}`} /></label>
      {access.is_group_admin && <label>Sucursal
        <select name="branch_id" required defaultValue="">
          <option value="" disabled>Seleccionar sucursal</option>
          {directory?.branches.map((branch) => <option key={branch.id} value={branch.id}>
            {directory.businesses.find(({ id }) => id === branch.business_id)?.name} · {branch.name}
          </option>)}
        </select>
      </label>}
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
    <p>{access.is_group_admin ? "Grupo Kiki" : access.branch_name}</p>
    {access.can_register ? <RegistrationForm access={access} /> :
      <p role="alert">Tu cuenta no tiene permiso para registrar usuarios.</p>}
  </main>}</AdminSession>;
}
