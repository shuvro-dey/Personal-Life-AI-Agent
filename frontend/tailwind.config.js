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
          primary: "#1C1E1C",
          secondary: "#575B56",
          muted: "#7A7E78",
        },
        forest: {
          50: "#EFF6F4",
          100: "#D7EAE5",
          200: "#B2D6CD",
          500: "#1F7A6E",
          600: "#176359",
          700: "#115E59",
          800: "#0F4C46",
          900: "#0B3834",
        },
        ochre: {
          50: "#FDF8EE",
          100: "#F9ECD4",
          200: "#F2D7A4",
          500: "#C97A16",
          600: "#B45309",
          700: "#92400E",
        },
        brand: {
          50: "#EFF6F4",
          100: "#D7EAE5",
          200: "#B2D6CD",
          300: "#82BEB0",
          400: "#3D9A8B",
          500: "#176359",
          600: "#115E59",
          700: "#0F4C46",
        },
        surface: {
          light: "#FFFFFF",
          warm: "#FBF9F5",
          sidebar: "#F2EFE9",
          dark: "#181A17",
          "dark-sidebar": "#131512",
        },
        page: {
          light: "#F7F5F0",
          dark: "#101210",
        },
        edge: {
          light: "#E6E2D8",
          strong: "#D5CFC2",
          dark: "#272B25",
        },
        status: {
          success: "#15803D",
          warning: "#B45309",
          danger: "#B91C1C",
          info: "#115E59",
        }
      },
      fontFamily: {
        sans: ["'Plus Jakarta Sans'", "Inter", "system-ui", "-apple-system", "sans-serif"],
        display: ["'Newsreader'", "Georgia", "serif"],
        bangla: ["'Hind Siliguri'", "sans-serif"],
      },
      borderRadius: {
        card: "14px",
        "card-sm": "10px",
        "card-lg": "18px",
        element: "8px",
      },
      boxShadow: {
        subtle: "0 1px 2px rgba(28, 30, 28, 0.04)",
        card: "0 2px 10px -2px rgba(28, 30, 28, 0.06), 0 1px 3px rgba(28, 30, 28, 0.04)",
        "card-hover": "0 8px 24px -6px rgba(28, 30, 28, 0.09), 0 2px 6px rgba(28, 30, 28, 0.04)",
      }
    },
  },
  plugins: [],
};
