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

const RAIL: Record<Ticket["status"], string> = {
  open: "border-l-ink-muted",
  answered: "border-l-signal",
  escalated: "border-l-human",
  closed: "border-l-line",
};

function Tag({ children, tone = "bg-paper text-ink-3" }: { children: React.ReactNode; tone?: string }) {
  return <span className={`rounded px-2 py-0.5 text-xs font-medium ${tone}`}>{children}</span>;
}

function Confidence({ value }: { value: number }) {
  return (
    <span className="flex items-center gap-2 text-xs text-ink-3" title="Confiance du classifieur">
      <span className="h-1.5 w-16 rounded-full bg-paper">
        <span className="block h-1.5 rounded-full bg-signal" style={{ width: `${Math.round(value * 100)}%` }} />
      </span>
      {Math.round(value * 100)} %
    </span>
  );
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
    setError("");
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
      <h1 className="page-title">Tickets</h1>
      <p className="page-lead">L&apos;IA trie chaque message et prépare une réponse. Rien n&apos;est envoyé sans votre validation.</p>
      {error && <p role="alert" className="mt-4 rounded-md bg-alert-soft px-3 py-2 text-sm text-alert">{error}</p>}
      <form onSubmit={create} className="panel mt-6 space-y-3">
        <input className="input" placeholder="Objet" value={subject} onChange={(e) => setSubject(e.target.value)} required aria-label="Objet" />
        <textarea className="input" rows={3} placeholder="Message du client" value={body} onChange={(e) => setBody(e.target.value)} required aria-label="Message du client" />
        <button className="btn">Créer et analyser</button>
      </form>
      <div className="mt-6 space-y-3">
        {tickets.map((t) => (
          <article key={t.id} className={`rounded-lg border border-l-4 border-line bg-white p-5 ${RAIL[t.status]}`}>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="mr-1 font-semibold">{t.subject}</h2>
              {t.category && <Tag>{t.category}</Tag>}
              {t.sentiment && <Tag tone={t.sentiment === "negatif" ? "bg-alert-soft text-alert" : undefined}>{t.sentiment}</Tag>}
              {t.priority === "urgent" && <Tag tone="bg-human-soft text-human">urgent</Tag>}
              <Tag tone={t.status === "escalated" ? "bg-human-soft text-human" : t.status === "answered" ? "bg-signal-soft text-signal-dark" : undefined}>{STATUS[t.status]}</Tag>
              {t.confidence !== null && <Confidence value={t.confidence} />}
            </div>
            <p className="mt-2 text-sm text-ink-3">{t.body}</p>
            {t.draft_reply !== null && (
              <label className="mt-3 block text-xs font-medium text-ink-3">
                Brouillon de réponse
                <textarea
                  className="input mt-1 text-ink"
                  rows={3}
                  defaultValue={t.draft_reply}
                  onBlur={(e) => saveDraft(t.id, e.target.value)}
                  disabled={t.status === "answered"}
                />
              </label>
            )}
            {t.status === "escalated" && t.draft_reply === null && (
              <p className="mt-3 text-sm text-human">L&apos;IA n&apos;a pas de réponse fiable dans vos documents. À traiter à la main.</p>
            )}
            <div className="mt-3 flex gap-2">
              {t.status !== "answered" && t.status !== "closed" && (
                <button className="btn-ghost" disabled={busyId === t.id} onClick={() => act(t.id, "/draft")}>
                  {busyId === t.id ? "Rédaction…" : "Générer une réponse"}
                </button>
              )}
              {t.draft_reply && t.status !== "answered" && (
                <button className="btn" disabled={busyId === t.id} onClick={() => act(t.id, "/approve")}>Valider et envoyer</button>
              )}
            </div>
          </article>
        ))}
        {tickets.length === 0 && <p className="text-sm text-ink-muted">Aucun ticket. Créez le premier ci-dessus.</p>}
      </div>
    </Shell>
  );
}
