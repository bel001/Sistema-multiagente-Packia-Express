import DashboardShell from '@/components/DashboardShell'
import Chatbot from '@/components/Chatbot'
export default function Page(){return <DashboardShell title="Asistente PackIA" subtitle="Consulta estados, trazabilidad, tarifas, restricciones y soporte usando herramientas internas autorizadas."><div className="mx-auto max-w-4xl"><Chatbot embedded/></div></DashboardShell>}
