/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: {
          950: '#0B1220',
          900: '#111A2C',
          800: '#1A2540',
          700: '#243256',
          600: '#33456F',
        },
        slate: {
          50: '#F5F7FA',
          100: '#E8ECF2',
          200: '#D4DBE6',
          400: '#8895AB',
          500: '#66738A',
        },
        signal: {
          approve: '#1F8A5F',
          approveBg: '#E7F5EE',
          escalate: '#B5750B',
          escalateBg: '#FBF0DC',
          reject: '#B1332C',
          rejectBg: '#FAE9E7',
          review: '#5B4FBA',
          reviewBg: '#EFEDFB',
        },
      },
      fontFamily: {
        display: ['"Fraunces"', 'ui-serif', 'Georgia', 'serif'],
        body: ['"Inter"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
    },
  },
  plugins: [],
}
