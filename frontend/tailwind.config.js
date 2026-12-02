/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        verity: {
          dark: '#0B132B',
          card: '#111C38',
          surface: '#1C2541',
          border: '#2A365D',
          hover: '#223055',
          accent: '#00E5FF',
          violet: '#8B5CF6',
          muted: '#8A99AD',
          danger: '#F43F5E',
          warning: '#F59E0B',
          success: '#10B981',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      }
    },
  },
  plugins: [],
}

