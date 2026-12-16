"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { token } from "@/services/api";

const LINKS = [
  { href: "/", label: "Tableau de bord" },
  { href: "/chat", label: "Assistant" },
  { href: "/tickets", label: "Tickets" },
  { href: "/documents", label: "Documents" },
  { href: "/quality", label: "Qualité IA" },
];

export default function Shell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!token.get()) router.replace("/login");
    else setReady(true);
  }, [router]);

  if (!ready) return null;
  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center gap-6 px-4 py-3">
          <span className="text-lg font-bold text-indigo-600">AIFlow</span>
          <nav className="flex flex-1 gap-4 text-sm">
            {LINKS.map((l) => (
              <Link
                key={l.href}
                href={l.href}
                className={path === l.href ? "font-semibold text-indigo-600" : "text-slate-600 hover:text-slate-900"}
              >
                {l.label}
              </Link>
            ))}
          </nav>
          <button
            className="btn-ghost"
            onClick={() => {
              token.clear();
              router.replace("/login");
            }}
          >
            Déconnexion
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-8">{children}</main>
    </div>
  );
}
