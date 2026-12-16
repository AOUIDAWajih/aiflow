"use client";

import { useState } from "react";
import Shell from "@/components/Shell";
import { api, type Answer } from "@/services/api";

type Turn = { question: string; answer?: Answer; error?: string };

export default function Chat() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);

  async function ask(e: React.FormEvent) {
    e.preventDefault();
    const question = q.trim();
    if (question.length < 3) return;
    setQ("");
    setBusy(true);
    const i = turns.length;
    setTurns((t) => [...t, { question }]);
    try {
      const answer = await api<Answer>("/rag/ask", { method: "POST", body: JSON.stringify({ question }) });
      setTurns((t) => t.map((x, k) => (k === i ? { ...x, answer } : x)));
    } catch (err) {
      setTurns((t) => t.map((x, k) => (k === i ? { ...x, error: (err as Error).message } : x)));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Shell>
      <h1 className="page-title">Assistant</h1>
      <p className="page-lead">Les réponses viennent uniquement de vos documents, avec leurs sources. Sans source fiable, l&apos;assistant le dit.</p>
      <div className="mt-6 space-y-5" aria-live="polite">
        {turns.length === 0 && <p className="text-sm text-ink-muted">Essayez : « Quels sont les délais de livraison ? »</p>}
        {turns.map((t, i) => (
          <div key={i} className="space-y-2">
            <div className="ml-auto w-fit max-w-xl rounded-lg bg-ink px-4 py-2 text-sm text-white">{t.question}</div>
            <div className="panel panel-body max-w-2xl text-sm">
              {!t.answer && !t.error && <p className="text-ink-muted">Recherche dans vos documents…</p>}
              {t.error && <p className="text-alert">{t.error}</p>}
              {t.answer && (
                <>
                  <p className={t.answer.answered ? "leading-relaxed" : "text-human"}>{t.answer.answer}</p>
                  <p className="mt-2 text-xs text-ink-muted">
                    {t.answer.latency_ms} ms · {t.answer.cost_usd.toFixed(5)} $
                  </p>
                  {t.answer.citations.length > 0 && (
                    <details className="mt-3 border-t border-line pt-3">
                      <summary className="cursor-pointer text-xs font-semibold text-signal-dark">
                        {t.answer.citations.length} source{t.answer.citations.length > 1 ? "s" : ""}
                      </summary>
                      <ul className="mt-2 space-y-2">
                        {t.answer.citations.map((c) => (
                          <li key={c.n} className="rounded-md bg-paper p-3 text-xs">
                            <b>[{c.n}] {c.filename}</b> <span className="text-ink-muted">· pertinence {c.score}</span>
                            <p className="mt-1 text-ink-3">{c.text}</p>
                          </li>
                        ))}
                      </ul>
                    </details>
                  )}
                </>
              )}
            </div>
          </div>
        ))}
      </div>
      <form onSubmit={ask} className="sticky bottom-4 mt-6 flex gap-2 rounded-lg bg-paper/90 py-2 backdrop-blur">
        <input className="input" placeholder="Posez une question sur vos documents" aria-label="Votre question" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn" disabled={busy}>{busy ? "…" : "Envoyer"}</button>
      </form>
    </Shell>
  );
}
