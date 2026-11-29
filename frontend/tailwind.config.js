/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0b1018",
        panel: "#111923",
        line: "#202c39",
        muted: "#8491a2",
        mint: "#66e3c4",
      },
      fontFamily: { sans: ["Inter", "Pretendard", "sans-serif"] },
    },
  },
  plugins: [],
};
