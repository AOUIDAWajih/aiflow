import type { Config } from "tailwindcss";

export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { DEFAULT: "#12171E", 2: "#1B222C", 3: "#2A3340", muted: "#8A96A6" },
        paper: "#F4F5F2",
        line: "#E3E5E0",
        signal: { DEFAULT: "#0E7C66", dark: "#0A5F4E", soft: "#E2F1ED" },
        human: { DEFAULT: "#B45309", soft: "#FCF0DC" },
        alert: { DEFAULT: "#B42318", soft: "#FCE8E6" },
      },
      fontFamily: { sans: ["var(--font-sans)", "system-ui", "sans-serif"] },
      keyframes: {
        grow: { from: { transform: "scaleX(0)" }, to: { transform: "scaleX(1)" } },
      },
      animation: { grow: "grow 0.7s cubic-bezier(.2,.7,.2,1) both" },
    },
  },
  plugins: [],
} satisfies Config;
