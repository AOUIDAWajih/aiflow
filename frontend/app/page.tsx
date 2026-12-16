"use client";

import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { api, type Stats } from "@/services/api";

function Kpi({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <div className="card">
      <p className="text-xs uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-bold">{value}</p>
      {hint && <p className="text-xs text-slate-400">{hint}</p>}
    </div>
  );
}

function Bars({ title, data }: { title: string; data: Record<string, number> }) {
  const max = Math.max(1, ...Object.values(data));
  const rows = Object.entries(data).sort((a, b) => b[1] - a[1]);
  return (
    <div className="card">
      <h2 className="mb-3 text-sm font-semibold">{title}</h2>
      {rows.length === 0 && <p className="text-sm text-slate-400">Aucune donnée.</p>}
      <div className="space-y-2">
        {rows.map(([k, v]) => (
          <div key={k} className="text-sm">
            <div className="flex justify-between">
              <span>{k}</span>
              <span className="text-slate-500">{v}</span>
            </div>
            <div className="h-2 rounded bg-slate-100">
              <div className="h-2 rounded bg-indigo-500" style={{ width: `${(v / max) * 100}%` }} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [s, setS] = useState<Stats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Stats>("/stats").then(setS).catch((e: Error) => setError(e.message));
  }, []);

  return (
    <Shell>
      <h1 className="mb-6 text-2xl font-bold">Tableau de bord</h1>
      {error && <p className="text-red-600">{error}</p>}
      {s && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <Kpi label="Tickets" value={s.tickets.total} />
            <Kpi label="Escaladés à un humain" value={`${Math.round(s.tickets.escalation_rate * 100)} %`} />
            <Kpi label="Documents" value={s.documents.total} hint={`${s.documents.chunks} passages`} />
            <Kpi label="Questions à l'IA" value={s.rag.questions} hint={`${Math.round(s.rag.answer_rate * 100)} % répondues`} />
            <Kpi label="Latence P95" value={`${s.rag.latency_ms_p95} ms`} />
            <Kpi label="Coût / question" value={`${s.rag.cost_usd_per_question.toFixed(5)} $`} hint={`total ${s.rag.cost_usd_total.toFixed(4)} $`} />
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <Bars title="Tickets par catégorie" data={s.tickets.by_category} />
            <Bars title="Tickets par statut" data={s.tickets.by_status} />
            <Bars title="Sentiment" data={s.tickets.by_sentiment} />
            <Bars title="Priorité" data={s.tickets.by_priority} />
          </div>
        </div>
      )}
    </Shell>
  );
}
