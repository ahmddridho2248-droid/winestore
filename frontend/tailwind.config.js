/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{svelte,js,ts}'],
  theme: {
    extend: {
      colors: {
        'bg-primary': '#0A0A0A',
        'bg-surface': '#141414',
        'bg-elevated': '#1E1E1E',
        'border-subtle': '#2A2A2A',
        'border-active': '#DC2626',
        'accent-red': '#B91C1C',
        'accent-red-hover': '#DC2626',
        'accent-red-muted': '#450A0A',
        'text-primary': '#F5F5F5',
        'text-secondary': '#A3A3A3',
        'text-muted': '#737373'
      },
      fontFamily: {
        serif: ['"Playfair Display"', 'Georgia', 'serif'],
        sans: ['"Inter"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace']
      },
      borderRadius: {
        none: '0px',
        sm: '2px'
      }
    }
  },
  plugins: []
};
