/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        background: 'rgb(15 23 42)',
        foreground: 'rgb(241 245 249)',
        card: 'rgb(30 41 59)',
        'card-foreground': 'rgb(241 245 249)',
        popover: 'rgb(30 41 59)',
        'popover-foreground': 'rgb(241 245 249)',
        primary: 'rgb(59 130 246)',
        'primary-foreground': 'rgb(255 255 255)',
        secondary: 'rgb(47 65 84)',
        'secondary-foreground': 'rgb(241 245 249)',
        muted: 'rgb(47 65 84)',
        'muted-foreground': 'rgb(148 163 184)',
        accent: 'rgb(59 130 246)',
        'accent-foreground': 'rgb(255 255 255)',
        destructive: 'rgb(239 68 68)',
        'destructive-foreground': 'rgb(255 255 255)',
        border: 'rgb(47 65 84)',
        input: 'rgb(47 65 84)',
        ring: 'rgb(59 130 246)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'gradient-flow': 'gradient-flow 2s linear infinite',
      },
      keyframes: {
        'gradient-flow': {
          '0%': { backgroundPosition: '0% 50%' },
          '50%': { backgroundPosition: '100% 50%' },
          '100%': { backgroundPosition: '0% 50%' },
        }
      },
    },
  },
  plugins: [],
}
