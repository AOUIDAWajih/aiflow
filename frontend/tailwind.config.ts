import type { Config } from "tailwindcss";

export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { DEFAULT: "#101828", 2: "#1D2939", 3: "#475467", muted: "#8A94A6" },
        paper: "#F5F6F8",
        line: "#E4E7EC",
        signal: { DEFAULT: "#0E7C66", dark: "#0A5F4E", soft: "#E3F2EE" },
        human: { DEFAULT: "#B54708", soft: "#FEF0DC" },
        alert: { DEFAULT: "#B42318", soft: "#FDE9E7" },
      },
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      borderRadius: { DEFAULT: "6px" },
      keyframes: { grow: { from: { transform: "scaleX(0)" }, to: { transform: "scaleX(1)" } } },
      animation: { grow: "grow 0.7s cubic-bezier(.2,.7,.2,1) both" },
    },
  },
  plugins: [],
} satisfies Config;
