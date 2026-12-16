"use client";

import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { api, type Stats } from "@/services/api";

function Fact({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <div className="border-t border-line pt-3">
      <p className="text-sm text-ink-3">{label}</p>
      <p className="mt-0.5 text-2xl font-bold tracking-tight">{value}</p>
      {hint && <p className="text-xs text-ink-muted">{hint}</p>}
    </div>
  );
}

function Bars({ title, data, tone = "bg-signal" }: { title: string; data: Record<string, number>; tone?: string }) {
  const max = Math.max(1, ...Object.values(data));
  const rows = Object.entries(data).sort((a, b) => b[1] - a[1]);
  return (
    <section className="panel panel-body">
      <h2 className="mb-4 text-sm font-semibold">{title}</h2>
      {rows.length === 0 && <p className="text-sm text-ink-muted">Aucune donnée pour l&apos;instant.</p>}
      <div className="space-y-3">
        {rows.map(([k, v]) => (
          <div key={k} className="text-sm">
            <div className="mb-1 flex justify-between">
              <span className="capitalize">{k}</span>
              <span className="text-ink-3">{v}</span>
            </div>
            <div className="h-1.5 rounded-full bg-paper">
              <div className={`h-1.5 origin-left animate-grow rounded-full ${tone}`} style={{ width: `${(v / max) * 100}%` }} />
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}

export default function Dashboard() {
  const [s, setS] = useState<Stats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Stats>("/stats").then(setS).catch((e: Error) => setError(e.message));
  }, []);

  const total = s?.tickets.total ?? 0;
  const escalated = s?.tickets.by_status.escalated ?? 0;
  const answered = s?.tickets.by_status.answered ?? 0;
  const pct = (n: number) => (total ? (n / total) * 100 : 0);

  return (
    <Shell>
      <h1 className="page-title">Vue d&apos;ensemble</h1>
      {error && <p role="alert" className="mt-4 rounded-md bg-alert-soft px-3 py-2 text-sm text-alert">{error}</p>}
      {!s && !error && <p className="mt-4 text-sm text-ink-muted">Chargement…</p>}
      {s && (
        <div className="mt-6 space-y-8">
          <section className="panel panel-body">
            <p className="text-lg font-semibold tracking-tight">
              {total === 0
                ? "Aucun ticket pour l'instant."
                : `${escalated} ticket${escalated > 1 ? "s" : ""} sur ${total} ${escalated > 1 ? "attendent" : "attend"} un humain.`}
            </p>
            <div className="mt-4 flex h-3 overflow-hidden rounded-full bg-paper" role="img" aria-label="Répartition des tickets par statut">
              <div className="origin-left animate-grow bg-signal" style={{ width: `${pct(answered)}%` }} />
              <div className="origin-left animate-grow bg-human" style={{ width: `${pct(escalated)}%` }} />
            </div>
            <div className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-sm text-ink-3">
              <span><span className="mr-2 inline-block h-2 w-2 rounded-full bg-signal" />Répondus : {answered}</span>
              <span><span className="mr-2 inline-block h-2 w-2 rounded-full bg-human" />À traiter par un humain : {escalated}</span>
              <span><span className="mr-2 inline-block h-2 w-2 rounded-full bg-line" />Autres : {total - answered - escalated}</span>
            </div>
          </section>
          <div className="grid grid-cols-2 gap-x-6 gap-y-5 md:grid-cols-3">
            <Fact label="Documents" value={s.documents.total} hint={`${s.documents.chunks} passages indexés`} />
            <Fact label="Questions posées à l'IA" value={s.rag.questions} hint={`${Math.round(s.rag.answer_rate * 100)} % avec réponse sourcée`} />
            <Fact label="Part de tickets escaladés" value={`${Math.round(s.tickets.escalation_rate * 100)} %`} />
            <Fact label="Latence (95e centile)" value={`${s.rag.latency_ms_p95} ms`} />
            <Fact label="Coût par question" value={`${s.rag.cost_usd_per_question.toFixed(5)} $`} hint={`total ${s.rag.cost_usd_total.toFixed(4)} $`} />
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <Bars title="Tickets par catégorie" data={s.tickets.by_category} />
            <Bars title="Tickets par statut" data={s.tickets.by_status} />
            <Bars title="Ton des messages" data={s.tickets.by_sentiment} />
            <Bars title="Priorité" data={s.tickets.by_priority} tone="bg-human" />
          </div>
        </div>
      )}
    </Shell>
  );
}
