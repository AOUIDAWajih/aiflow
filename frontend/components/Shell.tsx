"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { token } from "@/services/api";

const LINKS = [
  { href: "/", label: "Tableau de bord", d: "M3 12l9-8 9 8M5 10v10h14V10" },
  { href: "/tickets", label: "Tickets", d: "M4 6h16v4a2 2 0 000 4v4H4v-4a2 2 0 000-4V6z" },
  { href: "/chat", label: "Assistant", d: "M4 5h16v11H9l-5 4V5z" },
  { href: "/documents", label: "Documents", d: "M6 3h8l4 4v14H6V3zM14 3v4h4" },
  { href: "/quality", label: "Qualité IA", d: "M4 20V10M10 20V4M16 20v-8M22 20H2" },
];

function Icon({ d }: { d: string }) {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d={d} />
    </svg>
  );
}

export default function Shell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!token.get()) router.replace("/login");
    else setReady(true);
  }, [router]);

  if (!ready) return <div className="min-h-screen bg-paper" />;
  return (
    <div className="min-h-screen md:flex">
      <aside className="bg-ink text-white md:sticky md:top-0 md:h-screen md:w-60 md:shrink-0">
        <div className="flex items-center justify-between px-5 py-4 md:block md:py-6">
          <Link href="/" className="flex items-center gap-2 text-lg font-bold tracking-tight">
            <span className="grid h-7 w-7 place-items-center rounded-md bg-signal text-sm">A</span>
            AIFlow
          </Link>
          <button
            className="rounded-md px-2 py-1 text-sm text-ink-muted hover:bg-ink-2 hover:text-white md:hidden"
            onClick={() => {
              token.clear();
              router.replace("/login");
            }}
          >
            Quitter
          </button>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 md:flex-col md:pb-0" aria-label="Navigation principale">
          {LINKS.map((l) => {
            const active = path === l.href;
            return (
              <Link
                key={l.href}
                href={l.href}
                aria-current={active ? "page" : undefined}
                className={`flex shrink-0 items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                  active ? "bg-ink-3 text-white" : "text-ink-muted hover:bg-ink-2 hover:text-white"
                }`}
              >
                <Icon d={l.d} />
                {l.label}
              </Link>
            );
          })}
        </nav>
        <div className="hidden px-3 md:absolute md:bottom-5 md:block md:w-60">
          <button
            className="w-full rounded-md px-3 py-2 text-left text-sm text-ink-muted transition-colors hover:bg-ink-2 hover:text-white"
            onClick={() => {
              token.clear();
              router.replace("/login");
            }}
          >
            Se déconnecter
          </button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 px-5 py-8 md:px-10 md:py-10">
        <div className="mx-auto max-w-5xl">{children}</div>
      </main>
    </div>
  );
}
