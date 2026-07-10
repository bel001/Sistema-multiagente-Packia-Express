import './globals.css'
import type { Metadata } from 'next'
export const metadata:Metadata={title:{default:'PackIA Express',template:'%s | PackIA Express'},description:'Plataforma inteligente de gestión, automatización y trazabilidad de paquetería.',icons:{icon:'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="24" fill="%23081126"/><text x="50" y="64" font-size="46" text-anchor="middle" fill="%2322d3ee" font-family="Arial" font-weight="700">IA</text></svg>'}}
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="es"><body>{children}</body></html>}
