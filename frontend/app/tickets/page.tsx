"use client";

import { useCallback, useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { api, type Ticket } from "@/services/api";

const STATUS: Record<Ticket["status"], string> = {
  open: "Ouvert",
  answered: "Répondu",
  escalated: "À traiter par un humain",
  closed: "Clos",
};

function Badge({ children, tone }: { children: React.ReactNode; tone: string }) {
  return <span className={`rounded-full px-2 py-0.5 text-xs ${tone}`}>{children}</span>;
}

export default function Tickets() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api<Ticket[]>("/tickets").then(setTickets).catch((e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    await api("/tickets", { method: "POST", body: JSON.stringify({ subject, body }) });
    setSubject("");
    setBody("");
    load();
  }

  async function act(id: number, path: string) {
    setBusyId(id);
    try {
      await api(`/tickets/${id}${path}`, { method: "POST" });
      load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusyId(null);
    }
  }

  async function saveDraft(id: number, draft_reply: string) {
    await api(`/tickets/${id}`, { method: "PATCH", body: JSON.stringify({ draft_reply }) });
  }

  return (
    <Shell>
      <h1 className="mb-6 text-2xl font-bold">Tickets</h1>
      {error && <p className="mb-4 text-sm text-red-600">{error}</p>}
      <form onSubmit={create} className="card mb-6 space-y-3">
        <input className="input" placeholder="Objet" value={subject} onChange={(e) => setSubject(e.target.value)} required />
        <textarea className="input" rows={3} placeholder="Message du client" value={body} onChange={(e) => setBody(e.target.value)} required />
        <button className="btn">Créer et analyser</button>
      </form>
      <div className="space-y-4">
        {tickets.map((t) => (
          <div key={t.id} className="card">
            <div className="flex flex-wrap items-center gap-2">
              <b>{t.subject}</b>
              {t.category && <Badge tone="bg-slate-100">{t.category}</Badge>}
              {t.sentiment && <Badge tone={t.sentiment === "negatif" ? "bg-red-100 text-red-700" : "bg-slate-100"}>{t.sentiment}</Badge>}
              {t.priority === "urgent" && <Badge tone="bg-orange-100 text-orange-700">urgent</Badge>}
              <Badge tone={t.status === "escalated" ? "bg-amber-100 text-amber-800" : "bg-indigo-50 text-indigo-700"}>{STATUS[t.status]}</Badge>
              {t.confidence !== null && <span className="text-xs text-slate-400">confiance {Math.round(t.confidence * 100)} %</span>}
            </div>
            <p className="mt-2 text-sm text-slate-600">{t.body}</p>
            {t.draft_reply !== null && (
              <textarea
                className="input mt-3"
                rows={3}
                defaultValue={t.draft_reply}
                onBlur={(e) => saveDraft(t.id, e.target.value)}
                disabled={t.status === "answered"}
              />
            )}
            {t.status === "escalated" && t.draft_reply === null && (
              <p className="mt-2 text-sm text-amber-700">L'IA n'a pas de réponse fiable : à traiter manuellement.</p>
            )}
            <div className="mt-3 flex gap-2">
              {t.status !== "answered" && t.status !== "closed" && (
                <button className="btn-ghost" disabled={busyId === t.id} onClick={() => act(t.id, "/draft")}>Générer une réponse</button>
              )}
              {t.draft_reply && t.status !== "answered" && (
                <button className="btn" disabled={busyId === t.id} onClick={() => act(t.id, "/approve")}>Valider et envoyer</button>
              )}
            </div>
          </div>
        ))}
        {tickets.length === 0 && <p className="text-slate-400">Aucun ticket.</p>}
      </div>
    </Shell>
  );
}
