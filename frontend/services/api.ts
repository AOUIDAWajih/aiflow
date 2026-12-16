const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Ticket = {
  id: number;
  subject: string;
  body: string;
  status: "open" | "answered" | "escalated" | "closed";
  category: string | null;
  sentiment: string | null;
  priority: string | null;
  draft_reply: string | null;
  confidence: number | null;
  created_at: string;
};

export type Doc = {
  id: number;
  filename: string;
  kind: string;
  status: string;
  chunks: number;
  created_at: string;
};

export type Citation = {
  n: number;
  document_id: number;
  filename: string;
  chunk_index: number;
  score: number;
  text: string;
};

export type Answer = {
  answer: string;
  answered: boolean;
  citations: Citation[];
  latency_ms: number;
  cost_usd: number;
};

export type Stats = {
  tickets: {
    total: number;
    by_category: Record<string, number>;
    by_status: Record<string, number>;
    by_sentiment: Record<string, number>;
    by_priority: Record<string, number>;
    escalation_rate: number;
  };
  documents: { total: number; chunks: number };
  rag: {
    questions: number;
    answer_rate: number;
    latency_ms_p95: number;
    cost_usd_total: number;
    cost_usd_per_question: number;
  };
};

export const token = {
  get: () => (typeof window === "undefined" ? null : localStorage.getItem("aiflow_token")),
  set: (t: string) => localStorage.setItem("aiflow_token", t),
  clear: () => localStorage.removeItem("aiflow_token"),
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const t = token.get();
  if (t) headers.set("Authorization", `Bearer ${t}`);
  if (init.body && typeof init.body === "string") headers.set("Content-Type", "application/json");
  const res = await fetch(`${BASE}${path}`, { ...init, headers });
  if (res.status === 204) return undefined as T;
  if (res.status === 401 && t) {
    // Jeton expiré ou invalidé (ex. secret changé) : retour à la connexion
    token.clear();
    if (typeof window !== "undefined") window.location.href = "/login";
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, data.detail ?? "Erreur inattendue");
  return data as T;
}

export async function login(email: string, password: string): Promise<void> {
  const res = await fetch(`${BASE}/auth/login`, {
    method: "POST",
    body: new URLSearchParams({ username: email, password }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, data.detail ?? "Connexion impossible");
  token.set(data.access_token);
}

export async function register(email: string, password: string): Promise<void> {
  await api("/auth/register", { method: "POST", body: JSON.stringify({ email, password }) });
  await login(email, password);
}
