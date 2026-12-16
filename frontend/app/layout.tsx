import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AIFlow",
  description: "Plateforme IA de traitement des demandes clients",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
