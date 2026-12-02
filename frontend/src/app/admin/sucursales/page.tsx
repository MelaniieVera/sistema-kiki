"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { AdminSession } from "../productos/admin-session";
import { catalogRequest, messageOf, type GroupDirectory } from "../productos/api";
import styles from "../productos/products.module.css";

function Branches() {
  const [directory, setDirectory] = useState<GroupDirectory>();
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    catalogRequest<GroupDirectory>("group/branches", { signal: controller.signal })
      .then(setDirectory)
      .catch((failure) => { if (!controller.signal.aborted) setError(messageOf(failure)); });
    return () => controller.abort();
  }, []);

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    setError("");
    setNotice("");
    setBusy(true);
    try {
      const branch = await catalogRequest<GroupDirectory["branches"][number]>("group/branches", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.fromEntries(new FormData(form))),
      });
      setDirectory((current) => current && { ...current, branches: [...current.branches, branch] });
      setNotice(`Sucursal «${branch.name}» creada.`);
      form.reset();
    } catch (failure) {
      setError(messageOf(failure));
    } finally {
      setBusy(false);
    }
  }

  return <>
    {error && <p role="alert" className={styles.error}>{error}</p>}
    {notice && <p role="status" className={styles.notice}>{notice}</p>}
    <form className={styles.card} onSubmit={create}>
      <h2>Nueva sucursal</h2>
      <fieldset className={styles.fields} disabled={!directory || busy}>
        <label>Negocio<select name="business_id" required defaultValue="">
          <option value="" disabled>Seleccionar negocio</option>
          {directory?.businesses.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
        </select></label>
        <label>Nombre<input name="name" required maxLength={125} /></label>
        <label>Código, por ejemplo centro_norte<input name="code" required pattern="[a-z0-9_]{1,50}" maxLength={50} /></label>
      </fieldset>
      <button className={styles.primary} disabled={!directory || busy}>Crear sucursal</button>
    </form>
    {directory && <section>
      <h2>Sucursales activas</h2>
      <ul>{directory.branches.map((branch) => <li key={branch.id}>
        {directory.businesses.find(({ id }) => id === branch.business_id)?.name} · {branch.name}
      </li>)}</ul>
    </section>}
  </>;
}

export default function BranchesPage() {
  return <AdminSession>{(access, logout) => <main className={styles.main}>
    <div className={styles.heading}>
      <Link href="/admin/productos">Volver al catálogo</Link>
      <button onClick={logout}>Cerrar sesión</button>
    </div>
    <h1>Sucursales</h1>
    {access.is_group_admin ? <Branches /> : <p role="alert">Esta cuenta no tiene acceso de grupo.</p>}
  </main>}</AdminSession>;
}
