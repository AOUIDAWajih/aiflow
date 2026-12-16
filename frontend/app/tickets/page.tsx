"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Shell from "@/components/Shell";
import { api, type Ticket } from "@/services/api";

const STATUS: Record<Ticket["status"], { label: string; dot: string }> = {
  open: { label: "Ouvert", dot: "bg-ink-muted" },
  answered: { label: "Répondu", dot: "bg-signal" },
  escalated: { label: "À traiter par un humain", dot: "bg-human" },
  closed: { label: "Clos", dot: "bg-line" },
};
const FILTERS = [
  { key: "all", label: "Tous" },
  { key: "escalated", label: "Humain" },
  { key: "open", label: "Ouverts" },
  { key: "answered", label: "Répondus" },
] as const;

const when = (iso: string) =>
  new Date(iso).toLocaleString("fr-FR", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });

function Field({ label, value, tone }: { label: string; value: React.ReactNode; tone?: string }) {
  return (
    <div>
      <dt className="label">{label}</dt>
      <dd className={`mt-0.5 text-[13px] font-medium capitalize ${tone ?? ""}`}>{value}</dd>
    </div>
  );
}

export default function Tickets() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [filter, setFilter] = useState<(typeof FILTERS)[number]["key"]>("all");
  const [composing, setComposing] = useState(false);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api<Ticket[]>("/tickets").then(setTickets).catch((e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  const shown = useMemo(() => tickets.filter((t) => filter === "all" || t.status === filter), [tickets, filter]);
  const current = tickets.find((t) => t.id === selected) ?? shown[0] ?? null;

  async function create(e: React.FormEvent) {
    e.preventDefault();
    const t = await api<Ticket>("/tickets", { method: "POST", body: JSON.stringify({ subject, body }) });
    setSubject("");
    setBody("");
    setComposing(false);
    setSelected(t.id);
    load();
  }

  async function act(id: number, path: string) {
    setBusy(true);
    setError("");
    try {
      await api(`/tickets/${id}${path}`, { method: "POST" });
      load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function saveDraft(id: number, draft_reply: string) {
    await api(`/tickets/${id}`, { method: "PATCH", body: JSON.stringify({ draft_reply }) });
  }

  return (
    <Shell wide>
      <div className="flex min-h-screen flex-col md:h-screen md:flex-row">
        <section className="flex w-full shrink-0 flex-col border-b border-line bg-white md:w-[360px] md:border-b-0 md:border-r">
          <header className="flex items-center justify-between px-4 py-3">
            <h1 className="page-title">Tickets <span className="num text-sm font-normal text-ink-muted">{tickets.length}</span></h1>
            <button className="btn" onClick={() => setComposing(true)}>Nouveau</button>
          </header>
          <div className="flex gap-1 border-b border-line px-3 pb-2" role="tablist" aria-label="Filtrer par statut">
            {FILTERS.map((f) => (
              <button
                key={f.key}
                role="tab"
                aria-selected={filter === f.key}
                onClick={() => setFilter(f.key)}
                className={`rounded px-2.5 py-1 text-xs font-medium transition-colors ${filter === f.key ? "bg-ink text-white" : "text-ink-3 hover:bg-paper"}`}
              >
                {f.label}
              </button>
            ))}
          </div>
          <ul className="max-h-80 flex-1 overflow-y-auto md:max-h-none">
            {shown.map((t) => (
              <li key={t.id}>
                <button
                  onClick={() => { setSelected(t.id); setComposing(false); }}
                  className={`block w-full border-b border-line px-4 py-3 text-left transition-colors hover:bg-paper ${current?.id === t.id && !composing ? "bg-paper" : ""}`}
                >
                  <span className="flex items-center gap-2">
                    <span className={`h-2 w-2 shrink-0 rounded-full ${STATUS[t.status].dot}`} />
                    <span className="truncate font-medium">{t.subject}</span>
                    <span className="num ml-auto shrink-0 text-xs text-ink-muted">#{t.id}</span>
                  </span>
                  <span className="mt-1 block truncate pl-4 text-xs text-ink-3">{t.body}</span>
                  <span className="mt-1.5 flex gap-1.5 pl-4 text-[11px] text-ink-3">
                    {t.category && <span className="rounded bg-paper px-1.5 py-0.5">{t.category}</span>}
                    {t.priority === "urgent" && <span className="rounded bg-human-soft px-1.5 py-0.5 text-human">urgent</span>}
                    {t.sentiment === "negatif" && <span className="rounded bg-alert-soft px-1.5 py-0.5 text-alert">négatif</span>}
                  </span>
                </button>
              </li>
            ))}
            {shown.length === 0 && <li className="px-4 py-8 text-center text-[13px] text-ink-muted">Aucun ticket dans cette vue.</li>}
          </ul>
        </section>

        <section className="min-w-0 flex-1 overflow-y-auto px-5 py-6 md:px-10">
          {error && <p role="alert" className="mb-4 rounded bg-alert-soft px-3 py-2 text-[13px] text-alert">{error}</p>}
          {composing || (!current && tickets.length === 0) ? (
            <form onSubmit={create} className="mx-auto max-w-2xl space-y-3">
              <h2 className="page-title">Nouveau ticket</h2>
              <p className="page-lead">Collez le message du client. L&apos;IA le classe aussitôt, vous décidez de la suite.</p>
              <input className="input" placeholder="Objet" aria-label="Objet" value={subject} onChange={(e) => setSubject(e.target.value)} required />
              <textarea className="input" rows={6} placeholder="Message du client" aria-label="Message du client" value={body} onChange={(e) => setBody(e.target.value)} required />
              <div className="flex gap-2">
                <button className="btn-accent">Créer et analyser</button>
                {tickets.length > 0 && <button type="button" className="btn-ghost" onClick={() => setComposing(false)}>Annuler</button>}
              </div>
            </form>
          ) : current ? (
            <div className="mx-auto max-w-2xl">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="flex items-center gap-2 text-xs text-ink-3">
                    <span className={`h-2 w-2 rounded-full ${STATUS[current.status].dot}`} />
                    {STATUS[current.status].label} · <span className="num">#{current.id}</span> · {when(current.created_at)}
                  </p>
                  <h2 className="mt-1 text-xl font-semibold tracking-tight">{current.subject}</h2>
                </div>
              </div>
              <p className="mt-4 whitespace-pre-wrap rounded border border-line bg-white p-4 text-[13px] leading-relaxed">{current.body}</p>

              <section className="mt-6" aria-label="Analyse de l'IA">
                <h3 className="text-xs font-semibold text-ink-3">Analyse de l&apos;IA</h3>
                <dl className="mt-2 grid grid-cols-2 gap-4 rounded border border-line bg-white p-4 md:grid-cols-4">
                  <Field label="Catégorie" value={current.category ?? "–"} />
                  <Field label="Ton" value={current.sentiment ?? "–"} tone={current.sentiment === "negatif" ? "text-alert" : ""} />
                  <Field label="Priorité" value={current.priority ?? "–"} tone={current.priority === "urgent" ? "text-human" : ""} />
                  <div>
                    <dt className="label">Confiance</dt>
                    <dd className="mt-1.5 flex items-center gap-2">
                      <span className="h-1.5 w-full rounded-full bg-paper">
                        <span className="block h-1.5 rounded-full bg-signal" style={{ width: `${Math.round((current.confidence ?? 0) * 100)}%` }} />
                      </span>
                      <span className="num text-xs">{Math.round((current.confidence ?? 0) * 100)}%</span>
                    </dd>
                  </div>
                </dl>
              </section>

              <section className="mt-6" aria-label="Réponse">
                <h3 className="text-xs font-semibold text-ink-3">Réponse</h3>
                {current.draft_reply !== null ? (
                  <textarea
                    key={`${current.id}-${current.draft_reply}`}
                    className="input mt-2 leading-relaxed"
                    rows={6}
                    defaultValue={current.draft_reply}
                    onBlur={(e) => saveDraft(current.id, e.target.value)}
                    disabled={current.status === "answered"}
                    aria-label="Brouillon de réponse"
                  />
                ) : current.status === "escalated" ? (
                  <p className="mt-2 rounded border border-human/30 bg-human-soft px-4 py-3 text-[13px] text-human">
                    Aucune réponse fiable dans vos documents. Ce ticket est à traiter à la main.
                  </p>
                ) : (
                  <p className="mt-2 text-[13px] text-ink-muted">Pas encore de brouillon.</p>
                )}
                <div className="mt-3 flex gap-2">
                  {current.status !== "answered" && current.status !== "closed" && (
                    <button className="btn-ghost" disabled={busy} onClick={() => act(current.id, "/draft")}>
                      {busy ? "Rédaction…" : current.draft_reply ? "Régénérer" : "Générer une réponse"}
                    </button>
                  )}
                  {current.draft_reply && current.status !== "answered" && (
                    <button className="btn-accent" disabled={busy} onClick={() => act(current.id, "/approve")}>Valider et envoyer</button>
                  )}
                </div>
              </section>
            </div>
          ) : null}
        </section>
      </div>
    </Shell>
  );
}
