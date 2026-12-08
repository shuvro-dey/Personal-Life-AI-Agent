/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: {
          primary: "#17201D",
          secondary: "#5D6A65",
          muted: "#8A948F",
        },
        forest: {
          50: "#EFF6FF",
          100: "#DBEAFE",
          200: "#BFDBFE",
          300: "#93C5FD",
          400: "#60A5FA",
          500: "#3B82F6",
          600: "#2563EB",
          700: "#2563EB",
          800: "#1D4ED8",
          900: "#1E40AF",
        },
        ochre: {
          50: "#FEF3C7",
          100: "#FDE68A",
          200: "#FCD34D",
          500: "#D97706",
          600: "#B45309",
          700: "#92400E",
        },
        brand: {
          50: "#EFF6FF",
          100: "#DBEAFE",
          200: "#BFDBFE",
          300: "#93C5FD",
          400: "#60A5FA",
          500: "#3B82F6",
          600: "#2563EB",
          700: "#1D4ED8",
          800: "#1E40AF",
        },
        surface: {
          light: "#FFFFFF",
          warm: "#F8FAFF",
          sidebar: "#FFFFFF",
          muted: "#EEF2FB",
          dark: "#171E2E",
          "dark-sidebar": "#111827",
        },
        page: {
          light: "#F4F7FE",
          dark: "#0F1524",
        },
        edge: {
          light: "#E2E8F0",
          strong: "#CBD5E1",
          dark: "#26314E",
        },
        status: {
          success: "#1E7B34",
          warning: "#D97706",
          danger: "#B3261E",
          info: "#2563EB",
        },
      },
      fontFamily: {
        sans: ["'Plus Jakarta Sans'", "Inter", "'Noto Sans Bengali'", "system-ui", "-apple-system", "sans-serif"],
        display: ["'Plus Jakarta Sans'", "Inter", "system-ui", "sans-serif"],
        bangla: ["'Hind Siliguri'", "'Noto Sans Bengali'", "sans-serif"],
      },
      borderRadius: {
        card: "16px",
        "card-sm": "12px",
        "card-lg": "22px",
        element: "10px",
      },
      boxShadow: {
        subtle: "0 1px 3px rgba(16, 26, 23, 0.06), 0 1px 2px rgba(16, 26, 23, 0.04)",
        card: "0 6px 18px -6px rgba(16, 26, 23, 0.14), 0 2px 6px -2px rgba(16, 26, 23, 0.07)",
        "card-hover": "0 14px 32px -10px rgba(37, 99, 235, 0.22), 0 4px 12px -4px rgba(16, 26, 23, 0.09)",
        accent: "0 10px 22px -8px rgba(37, 99, 235, 0.45)",
      },
    },
  },
  plugins: [],
};
