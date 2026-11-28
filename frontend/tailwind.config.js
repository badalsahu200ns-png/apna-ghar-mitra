/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: "#13856A",
          dark: "#08634F",
          soft: "#E7F4F0",
          bg: "#F7F8F5",
          surface: "#FFFFFF",
          text: "#192B25",
          muted: "#68766F",
          border: "#E5EAE6",
          warning: "#E8A23B",
          danger: "#D9534F",
          success: "#24966E",
        },
      },
      fontFamily: {
        sans: [
          "Inter",
          "Noto Sans Devanagari",
          "Noto Sans Oriya",
          "Noto Sans Bengali",
          "Noto Sans Tamil",
          "system-ui",
          "sans-serif",
        ],
      },
      boxShadow: {
        card: "0 1px 3px 0 rgba(25, 43, 37, 0.06), 0 1px 2px -1px rgba(25, 43, 37, 0.04)",
        elevated: "0 10px 25px -5px rgba(25, 43, 37, 0.08), 0 4px 10px -4px rgba(25, 43, 37, 0.04)",
      },
    },
  },
  plugins: [],
};
