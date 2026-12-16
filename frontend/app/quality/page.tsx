"use client";

import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { api } from "@/services/api";

type Num = Record<string, unknown>;
type Quality = {
  classifier: { tfidf: Num | null; st: Num | null };
  rag: { hash: Num | null; st: Num | null };
  llm: Record<string, Num>;
  loadtest: { conditions: string; results: Num[] } | null;
  active: { embedder: string; llm_provider: string; llm_model: string };
  notes: string[];
};

const fmt = (v: unknown) => (typeof v === "number" ? (Number.isInteger(v) ? String(v) : String(Math.round(v * 1000) / 1000)) : "–");
const head = (o: Num | null | undefined, h: string) => (o && typeof o[h] === "object" ? (o[h] as Num) : null);

function Table({ title, cols, rows }: { title: string; cols: string[]; rows: (string | number | null)[][] }) {
  return (
    <section className="card">
      <h2 className="mb-3 font-semibold">{title}</h2>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-slate-500">
            {cols.map((c) => (
              <th key={c} className="py-1 pr-4 font-medium">{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-t border-slate-100">
              {r.map((c, j) => (
                <td key={j} className="py-1 pr-4">{c ?? "–"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export default function QualityPage() {
  const [q, setQ] = useState<Quality | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Quality>("/quality").then(setQ).catch((e: Error) => setError(e.message));
  }, []);

  const clf = (name: string, m: Num | null) => [
    name,
    fmt(head(m, "category")?.macro_f1),
    fmt(head(m, "sentiment")?.macro_f1),
    fmt(head(m, "priority")?.macro_f1),
  ];
  const rag = (name: string, m: Num | null) => [
    name,
    fmt(m?.["recall@1"]),
    fmt(m?.["recall@5"]),
    fmt(m?.mrr),
    fmt(m?.abstention_rate_off_topic),
    fmt(m?.retrieval_latency_ms_p95),
  ];

  return (
    <Shell>
      <h1 className="mb-1 text-2xl font-bold">Qualité IA</h1>
      <p className="mb-6 text-sm text-slate-600">
        Résultats mesurés sur des jeux d&apos;évaluation, régénérables avec les scripts du dépôt. Rien n&apos;est estimé à la main.
      </p>
      {error && <p className="text-red-600">{error}</p>}
      {q && (
        <div className="space-y-6">
          <p className="text-sm text-slate-500">
            Configuration active : embeddings <b>{q.active.embedder}</b>, LLM <b>{q.active.llm_provider}</b>
            {q.active.llm_provider !== "extractive" && <> ({q.active.llm_model})</>}.
          </p>
          <Table
            title="Classification des tickets (F1 macro, 40 messages d'évaluation)"
            cols={["Modèle", "Catégorie", "Sentiment", "Priorité"]}
            rows={[clf("TF-IDF (référence)", q.classifier.tfidf), clf("Embeddings multilingues", q.classifier.st)]}
          />
          <Table
            title="Recherche documentaire (24 questions dont 6 hors sujet)"
            cols={["Embeddings", "Recall@1", "Recall@5", "MRR", "Abstention hors sujet", "Latence p95 (ms)"]}
            rows={[rag("Lexical (référence)", q.rag.hash), rag("Multilingues", q.rag.st)]}
          />
          <Table
            title="Génération de réponses (LLM)"
            cols={["Modèle", "Fidélité", "Exactitude", "Citations", "Latence p95 (ms)", "Coût / réponse ($)"]}
            rows={Object.entries(q.llm).map(([name, m]) => [
              name,
              fmt(m.faithfulness),
              fmt(m.correctness),
              fmt(m.citation_rate),
              fmt(m.latency_ms_p95),
              typeof m.cost_usd_per_answer === "number" ? m.cost_usd_per_answer.toFixed(6) : "–",
            ])}
          />
          {q.loadtest && (
            <Table
              title="Test de charge"
              cols={["Scénario", "Requêtes", "Erreurs", "p50 (ms)", "p95 (ms)", "Req/s"]}
              rows={q.loadtest.results.map((m) => [
                String(m.endpoint),
                fmt(m.requests),
                fmt(m.errors),
                fmt(m.p50_ms),
                fmt(m.p95_ms),
                fmt(m.rps),
              ])}
            />
          )}
          <section className="card">
            <h2 className="mb-2 font-semibold">Limites à connaître</h2>
            <ul className="list-disc space-y-1 pl-5 text-sm text-slate-600">
              {q.notes.map((n) => (
                <li key={n}>{n}</li>
              ))}
              {q.loadtest && <li>{q.loadtest.conditions}.</li>}
            </ul>
          </section>
        </div>
      )}
    </Shell>
  );
}
