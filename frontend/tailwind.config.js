/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        nb: {
          bg: '#FFF8EE',
          ink: '#111111',
          coral: '#FF6B6B',
          purple: '#A78BFA',
          teal: '#4ECDC4',
          yellow: '#FFE66D',
          pink: '#FFD6D6',
          sky: '#74C0FC',
          peach: '#FF9F68',
        },
      },
      fontFamily: {
        sans: ['"Space Grotesk"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', 'monospace'],
      },
      boxShadow: {
        brutal: '4px 4px 0px #111111',
        'brutal-sm': '2px 2px 0px #111111',
        'brutal-lg': '6px 6px 0px #111111',
      },
    },
  },
  plugins: [],
};
