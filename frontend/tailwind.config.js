/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: '#09090B',
        surface: '#111114',
        raised: '#18181B',
        acid: '#A3E635',
        amber: '#F59E0B',
        crimson: '#EF4444',
        ink: '#F4F4F5',
        muted: '#A1A1AA',
      },
      fontFamily: {
        sans: ['Inter', 'Plus Jakarta Sans', 'system-ui', 'sans-serif'],
        display: ['"Plus Jakarta Sans"', 'Inter', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        glow: '0 0 0 1px rgba(163,230,53,0.25), 0 8px 40px -12px rgba(163,230,53,0.35)',
        panel: '0 20px 60px -30px rgba(0,0,0,0.9)',
      },
      keyframes: {
        'fade-up': {
          '0%': { opacity: 0, transform: 'translateY(8px)' },
          '100%': { opacity: 1, transform: 'translateY(0)' },
        },
        shimmer: {
          '100%': { transform: 'translateX(100%)' },
        },
        pulsebar: {
          '0%,100%': { opacity: 0.35 },
          '50%': { opacity: 1 },
        },
      },
      animation: {
        'fade-up': 'fade-up .35s ease-out both',
        shimmer: 'shimmer 1.6s infinite',
        pulsebar: 'pulsebar 1.8s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}
