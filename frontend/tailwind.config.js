/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#efe9da",
        card: "#faf6ea",
        ink: "#15170f",
        muted: "#6c6a5d",
        line: "#c9c2ae",
        signal: "#e8551f",
        acid: "#c6ef4b",
        forest: "#1f513d",
        rust: "#a63a1f",
        amber: "#d99a1c",
        sky: "#2f6f8f"
      },
      fontFamily: {
        display: ["Fraunces", "Georgia", "serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "monospace"]
      },
      boxShadow: {
        hard: "5px 5px 0 0 #15170f",
        hardSm: "3px 3px 0 0 #15170f",
        hardSignal: "5px 5px 0 0 #e8551f"
      },
      backgroundImage: {
        "paper-grid":
          "linear-gradient(to right, rgba(21,23,15,0.055) 1px, transparent 1px), linear-gradient(to bottom, rgba(21,23,15,0.055) 1px, transparent 1px)"
      },
      backgroundSize: {
        grid: "28px 28px"
      }
    }
  },
  plugins: []
};
