/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['Outfit', 'sans-serif'],
        body: ['DM Sans', 'sans-serif'],
      },
      colors: {
        // Core palette — dark cartographic
        navy: {
          950: '#050810',
          900: '#0a0e1a',
          800: '#0f1629',
          700: '#151d38',
          600: '#1c2647',
          500: '#283558',
        },
        // Signal amber — like road warning signs
        amber: {
          50: '#fff9eb',
          100: '#ffefc6',
          200: '#ffe099',
          300: '#ffcc5c',
          400: '#f5b731',
          500: '#e5a00f',
          600: '#cc7d09',
          700: '#a85a0c',
          800: '#894710',
          900: '#713b12',
        },
        // Safety greens
        safe: {
          50: '#ecfdf5',
          100: '#d1fae5',
          200: '#a7f3d0',
          300: '#6ee7b7',
          400: '#34d399',
          500: '#10b981',
          600: '#059669',
          700: '#047857',
        },
        // Danger reds
        danger: {
          50: '#fef2f2',
          100: '#fee2e2',
          200: '#fecaca',
          300: '#fca5a5',
          400: '#f87171',
          500: '#ef4444',
          600: '#dc2626',
          700: '#b91c1c',
        },
        // Legacy aliases
        primary: '#e5a00f',
        warning: '#f97316',
      },
      boxShadow: {
        'glow-amber': '0 0 20px -5px rgba(229, 160, 15, 0.4)',
        'glow-safe': '0 0 20px -5px rgba(16, 185, 129, 0.4)',
        'glow-danger': '0 0 20px -5px rgba(239, 68, 68, 0.4)',
        'panel': '0 4px 30px rgba(0, 0, 0, 0.5)',
      },
      backgroundImage: {
        'topo-pattern': `url("data:image/svg+xml,%3Csvg width='60' height='60' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M30 0c16.569 0 30 13.431 30 30 0 16.569-13.431 30-30 30C13.431 60 0 46.569 0 30 0 13.431 13.431 0 30 0z' fill='none' stroke='%23ffffff' stroke-width='0.3' opacity='0.04'/%3E%3C/svg%3E")`,
      },
      animation: {
        'fade-in': 'fadeIn 0.4s ease-out',
        'slide-up': 'slideUp 0.4s ease-out',
        'slide-down': 'slideDown 0.3s ease-out',
        'pulse-ring': 'pulseRing 2s ease-out infinite',
        'glow': 'glow 2s ease-in-out infinite alternate',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(12px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideDown: {
          '0%': { opacity: '0', transform: 'translateY(-8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        pulseRing: {
          '0%': { boxShadow: '0 0 0 0 rgba(239, 68, 68, 0.6)' },
          '70%': { boxShadow: '0 0 0 12px rgba(239, 68, 68, 0)' },
          '100%': { boxShadow: '0 0 0 0 rgba(239, 68, 68, 0)' },
        },
        glow: {
          '0%': { boxShadow: '0 0 5px rgba(229, 160, 15, 0.2)' },
          '100%': { boxShadow: '0 0 20px rgba(229, 160, 15, 0.4)' },
        },
      },
    },
  },
  plugins: [],
}
