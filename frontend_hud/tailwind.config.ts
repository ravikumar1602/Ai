import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        midnight: "#08131f",
        slatepanel: "#10263a",
        glowcyan: "#4ce7ff",
        signalamber: "#ffb14d",
        accentmint: "#5fffd7"
      },
      fontFamily: {
        display: ["Orbitron", "Rajdhani", "Exo 2", "sans-serif"],
        body: ["Rajdhani", "Saira", "sans-serif"]
      },
      boxShadow: {
        hud: "0 0 40px rgba(76, 231, 255, 0.18)"
      },
      animation: {
        pulsegrid: "pulsegrid 6s ease-in-out infinite",
        risein: "risein 0.9s ease forwards",
        drift: "drift 12s linear infinite"
      },
      keyframes: {
        pulsegrid: {
          "0%,100%": { opacity: "0.45" },
          "50%": { opacity: "0.95" }
        },
        risein: {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" }
        },
        drift: {
          "0%": { transform: "translateX(0)" },
          "50%": { transform: "translateX(20px)" },
          "100%": { transform: "translateX(0)" }
        }
      }
    }
  },
  plugins: []
};

export default config;
