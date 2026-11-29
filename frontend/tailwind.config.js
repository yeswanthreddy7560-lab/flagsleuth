/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#e8e7df",
        card: "#fbfaf6",
        ink: "#10201f",
        muted: "#5c6863",
        line: "#c3c8bd",
        signal: "#d94524",
        acid: "#cbe84a",
        forest: "#175844",
        rust: "#9b3320",
        amber: "#c98a16",
        sky: "#2d6d86"
      },
      fontFamily: {
        display: ["Newsreader", "Georgia", "serif"],
        sans: ["DM Sans", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "monospace"]
      },
      boxShadow: {
        hard: "4px 4px 0 0 #10201f",
        hardSm: "2px 2px 0 0 #10201f",
        hardSignal: "4px 4px 0 0 #d94524"
      },
      backgroundImage: {
        "paper-grid":
          "linear-gradient(to right, rgba(16,32,31,0.06) 1px, transparent 1px), linear-gradient(to bottom, rgba(16,32,31,0.06) 1px, transparent 1px)"
      },
      backgroundSize: {
        grid: "28px 28px"
      }
    }
  },
  plugins: []
};
