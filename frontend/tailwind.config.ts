import type { Config } from 'tailwindcss'
const config: Config = {
  content: ['./app/**/*.{js,ts,jsx,tsx}', './components/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: { brand: { 50:'#eff6ff', 500:'#0ea5e9', 700:'#0369a1', 950:'#0f172a' } },
      boxShadow: { soft: '0 20px 60px rgba(15,23,42,0.12)' }
    }
  },
  plugins: []
}
export default config
