"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { token } from "@/services/api";

const LINKS = [
  { href: "/", label: "Vue d'ensemble", d: "M4 13h7V4H4v9zm9 7h7V11h-7v9zM4 20h7v-5H4v5zM13 9h7V4h-7v5z" },
  { href: "/tickets", label: "Tickets", d: "M4 6h16v4a2 2 0 000 4v4H4v-4a2 2 0 000-4V6z" },
  { href: "/chat", label: "Assistant", d: "M4 5h16v11H9l-5 4V5z" },
  { href: "/documents", label: "Documents", d: "M6 3h8l4 4v14H6V3zM14 3v4h4" },
  { href: "/quality", label: "Qualité IA", d: "M4 20V10M10 20V4M16 20v-8M22 20H2" },
];

function Icon({ d }: { d: string }) {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d={d} />
    </svg>
  );
}

export default function Shell({ children, wide = false }: { children: React.ReactNode; wide?: boolean }) {
  const router = useRouter();
  const path = usePathname();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!token.get()) router.replace("/login");
    else setReady(true);
  }, [router]);

  const logout = () => {
    token.clear();
    router.replace("/login");
  };

  if (!ready) return <div className="min-h-screen bg-paper" />;
  return (
    <div className="min-h-screen md:flex">
      <aside className="flex flex-col border-b border-line bg-white md:sticky md:top-0 md:h-screen md:w-56 md:shrink-0 md:border-b-0 md:border-r">
        <div className="flex items-center justify-between px-4 py-3 md:py-5">
          <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight">
            <span className="grid h-6 w-6 place-items-center rounded bg-ink font-mono text-xs text-white">Af</span>
            AIFlow
          </Link>
          <button className="text-[13px] text-ink-3 md:hidden" onClick={logout}>Quitter</button>
        </div>
        <nav className="flex gap-0.5 overflow-x-auto px-2 pb-2 md:flex-col md:pb-0" aria-label="Navigation principale">
          {LINKS.map((l) => {
            const active = path === l.href;
            return (
              <Link
                key={l.href}
                href={l.href}
                aria-current={active ? "page" : undefined}
                className={`relative flex shrink-0 items-center gap-2.5 rounded px-3 py-1.5 text-[13px] font-medium transition-colors ${
                  active ? "bg-paper text-ink" : "text-ink-3 hover:bg-paper hover:text-ink"
                }`}
              >
                {active && <span className="absolute inset-y-1.5 left-0 hidden w-0.5 rounded bg-signal md:block" />}
                <Icon d={l.d} />
                {l.label}
              </Link>
            );
          })}
        </nav>
        <div className="mt-auto hidden border-t border-line p-2 md:block">
          <button className="w-full rounded px-3 py-1.5 text-left text-[13px] text-ink-3 transition-colors hover:bg-paper hover:text-ink" onClick={logout}>
            Se déconnecter
          </button>
        </div>
      </aside>
      <main className={`min-w-0 flex-1 ${wide ? "" : "px-5 py-7 md:px-10 md:py-9"}`}>
        {wide ? children : <div className="mx-auto max-w-5xl">{children}</div>}
      </main>
    </div>
  );
}
