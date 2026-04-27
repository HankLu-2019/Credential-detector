/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        base: "#0a0b0e",
        surface: "#111318",
        raised: "#1a1d28",
        edge: "#252836",
        content: {
          primary: "#e8eaf0",
          secondary: "#8b8fa8",
          muted: "#4b5063",
        },
        sev: {
          high: "#ff3355",
          medium: "#f59e0b",
          low: "#60a5fa",
        },
        accent: "#22d3ee",
        success: "#22c55e",
      },
      fontFamily: {
        ui: ["Outfit", "system-ui", "sans-serif"],
        mono: ['"Fira Code"', '"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      animation: {
        "fade-up": "fadeUp 0.35s ease both",
        "fade-in": "fadeIn 0.25s ease both",
        "pulse-slow": "pulseSlow 2.5s ease-in-out infinite",
      },
      keyframes: {
        fadeUp: {
          from: { opacity: "0", transform: "translateY(8px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        fadeIn: {
          from: { opacity: "0" },
          to: { opacity: "1" },
        },
        pulseSlow: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.4" },
        },
      },
      boxShadow: {
        card: "0 1px 3px rgba(0,0,0,0.5), 0 0 0 1px rgba(255,255,255,0.04)",
        "card-hover":
          "0 4px 16px rgba(0,0,0,0.6), 0 0 0 1px rgba(255,255,255,0.06)",
        glow: "0 0 0 1px rgba(34,211,238,0.3), 0 4px 20px rgba(34,211,238,0.1)",
      },
    },
  },
  plugins: [],
};
