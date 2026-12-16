"use client";

import { useCallback, useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { api, type Doc } from "@/services/api";

export default function Documents() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api<Doc[]>("/documents").then(setDocs).catch((e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function upload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setError("");
    const form = new FormData();
    form.append("file", file);
    try {
      await api("/documents", { method: "POST", body: form });
      load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  }

  async function remove(id: number) {
    await api(`/documents/${id}`, { method: "DELETE" });
    load();
  }

  return (
    <Shell>
      <h1 className="page-title">Documents</h1>
      <p className="page-lead">Importez vos FAQ, conditions et guides : ils servent de seule source aux réponses.</p>
      <div className="panel panel-body mt-6">
        <label className="text-sm font-medium">Importer un document (PDF, DOCX, CSV, TXT)</label>
        <input className="mt-2 block text-sm" type="file" accept=".pdf,.docx,.csv,.txt,.md" onChange={upload} disabled={busy} />
        {busy && <p className="mt-2 text-sm text-ink-3">Indexation en cours…</p>}
        {error && <p className="mt-2 text-sm text-alert">{error}</p>}
      </div>
      <div className="panel panel-body mt-4 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-ink-3">
            <tr><th className="pb-2">Fichier</th><th>Type</th><th>Statut</th><th>Passages</th><th /></tr>
          </thead>
          <tbody>
            {docs.map((d) => (
              <tr key={d.id} className="border-t border-line">
                <td className="py-2">{d.filename}</td>
                <td>{d.kind}</td>
                <td className={d.status === "indexed" ? "text-signal-dark" : "text-alert"}>{d.status}</td>
                <td>{d.chunks}</td>
                <td className="text-right"><button className="btn-ghost" onClick={() => remove(d.id)}>Supprimer</button></td>
              </tr>
            ))}
            {docs.length === 0 && <tr><td colSpan={5} className="py-4 text-ink-muted">Aucun document.</td></tr>}
          </tbody>
        </table>
      </div>
    </Shell>
  );
}
