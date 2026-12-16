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
      <h1 className="mb-1 text-2xl font-bold">Assistant</h1>
      <p className="mb-6 text-sm text-slate-500">Les réponses viennent uniquement de vos documents, avec leurs sources.</p>
      <div className="space-y-4">
        {turns.map((t, i) => (
          <div key={i} className="space-y-2">
            <div className="ml-auto max-w-xl rounded-xl bg-indigo-600 px-4 py-2 text-sm text-white">{t.question}</div>
            <div className="card max-w-2xl text-sm">
              {!t.answer && !t.error && <p className="text-slate-400">Recherche en cours…</p>}
              {t.error && <p className="text-red-600">{t.error}</p>}
              {t.answer && (
                <>
                  <p className={t.answer.answered ? "" : "text-slate-500"}>{t.answer.answer}</p>
                  <p className="mt-2 text-xs text-slate-400">
                    {t.answer.latency_ms} ms · {t.answer.cost_usd.toFixed(5)} $
                  </p>
                  {t.answer.citations.length > 0 && (
                    <details className="mt-2">
                      <summary className="cursor-pointer text-xs text-indigo-600">Sources ({t.answer.citations.length})</summary>
                      <ul className="mt-2 space-y-2">
                        {t.answer.citations.map((c) => (
                          <li key={c.n} className="rounded-lg bg-slate-50 p-2 text-xs">
                            <b>[{c.n}] {c.filename}</b> <span className="text-slate-400">· pertinence {c.score}</span>
                            <p className="mt-1 text-slate-600">{c.text}</p>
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
      <form onSubmit={ask} className="mt-6 flex gap-2">
        <input className="input" placeholder="Posez une question sur vos documents…" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn" disabled={busy}>Envoyer</button>
      </form>
    </Shell>
  );
}
