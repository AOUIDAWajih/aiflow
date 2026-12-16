"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { login, register } from "@/services/api";

const POINTS = [
  "Réponses uniquement tirées de vos documents, avec leurs sources",
  "Chaque ticket trié par catégorie, ton et priorité",
  "Un humain valide avant tout envoi",
];

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await (mode === "login" ? login : register)(email, password);
      router.replace("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur");
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen md:grid md:grid-cols-[1.1fr_1fr]">
      <section className="flex flex-col justify-between bg-ink px-8 py-10 text-white md:px-14 md:py-14">
        <div className="flex items-center gap-2 text-lg font-bold tracking-tight">
          <span className="grid h-7 w-7 place-items-center rounded-md bg-signal text-sm">A</span>
          AIFlow
        </div>
        <div className="my-12 md:my-0">
          <h1 className="max-w-md text-3xl font-bold leading-tight tracking-tight md:text-4xl">
            Le support client répond vite, et ne répond jamais au hasard.
          </h1>
          <ul className="mt-8 space-y-3 text-sm text-ink-muted">
            {POINTS.map((p) => (
              <li key={p} className="flex gap-3">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-signal" />
                {p}
              </li>
            ))}
          </ul>
        </div>
        <p className="text-xs text-ink-muted">Résultats mesurés et limites publiées dans la page Qualité IA.</p>
      </section>
      <section className="flex items-center justify-center px-6 py-12">
        <form onSubmit={submit} className="w-full max-w-sm space-y-4">
          <div>
            <h2 className="text-xl font-bold tracking-tight">
              {mode === "login" ? "Se connecter" : "Créer un compte"}
            </h2>
            <p className="mt-1 text-sm text-ink-3">
              {mode === "login" ? "Accédez à votre espace." : "8 caractères minimum pour le mot de passe."}
            </p>
          </div>
          <label className="block text-sm font-medium">
            E-mail
            <input className="input mt-1" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <label className="block text-sm font-medium">
            Mot de passe
            <input className="input mt-1" type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} required />
          </label>
          {error && <p role="alert" className="rounded-md bg-alert-soft px-3 py-2 text-sm text-alert">{error}</p>}
          <button className="btn w-full" disabled={busy}>
            {busy ? "Connexion…" : mode === "login" ? "Se connecter" : "Créer le compte"}
          </button>
          <button type="button" className="w-full text-sm text-ink-3 underline-offset-2 hover:underline" onClick={() => setMode(mode === "login" ? "register" : "login")}>
            {mode === "login" ? "Pas de compte ? Créer un compte" : "Déjà un compte ? Se connecter"}
          </button>
        </form>
      </section>
    </div>
  );
}
