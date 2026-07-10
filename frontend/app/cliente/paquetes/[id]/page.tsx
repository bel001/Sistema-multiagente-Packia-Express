'use client'

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import Link from 'next/link'
import DashboardShell from '@/components/DashboardShell'
import MetricCard from '@/components/MetricCard'
import SectionCard from '@/components/SectionCard'
import StatusBadge from '@/components/StatusBadge'
import Timeline from '@/components/Timeline'
import WorkflowProgress from '@/components/WorkflowProgress'
import EmptyState from '@/components/EmptyState'
import { Icons } from '@/components/icons'
import { api, currency, DeliveryAttempt, formatDate, Package } from '@/lib/api'

export default function Page() {
  const params = useParams<{ id: string }>()
  const [pkg, setPkg] = useState<Package | null>(null)
  const [history, setHistory] = useState<any[]>([])
  const [attempts, setAttempts] = useState<DeliveryAttempt[]>([])
  const [error, setError] = useState('')
  const [paying, setPaying] = useState(false)
  const [paymentMessage, setPaymentMessage] = useState('')

  useEffect(() => {
    Promise.all([
      api(`/packages/${params.id}`),
      api(`/packages/${params.id}/timeline`),
      api(`/packages/${params.id}/delivery-attempts`).catch(() => []),
    ])
      .then(([packageData, timelineData, attemptData]) => {
        setPkg(packageData)
        setHistory(timelineData)
        setAttempts(attemptData)
      })
      .catch((e: Error) => setError(e.message))
  }, [params.id])

  async function reloadPackage() {
    const packageData = await api(`/packages/${params.id}`)
    setPkg(packageData)
  }

  async function pay(method: 'tarjeta_prueba' | 'yape_simulado' | 'efectivo_agencia') {
    setPaying(true)
    setError('')
    setPaymentMessage('')
    try {
      const result = await api(`/packages/${params.id}/pay`, { method: 'POST', body: JSON.stringify({ method }) })
      setPkg(result.package)
      setPaymentMessage(result.automation_resumed
        ? 'Pago aprobado. La automatización se reanudó y el paquete continuó hacia despacho.'
        : result.message)
      const timelineData = await api(`/packages/${params.id}/timeline`)
      setHistory(timelineData)
    } catch (e: any) {
      setError(e.message)
    } finally { setPaying(false) }
  }

  return (
    <DashboardShell
      title={pkg ? `Envío ${pkg.code}` : 'Detalle del envío'}
      subtitle="Consulta el avance real, la ruta, las alertas y cada evento de tu paquete."
      actions={(
        <>
          <Link href="/cliente/mis-paquetes" className="btn-secondary">Volver</Link>
          {pkg?.status === 'Registrado' && <Link href={`/cliente/mis-paquetes?cancel=${pkg.id}`} className="btn-secondary">Gestionar solicitud</Link>}
          <Link href={`/cliente/reclamos?package=${params.id}`} className="btn-primary"><Icons.ticket className="h-4 w-4" />Crear reclamo</Link>
        </>
      )}
    >
      {error ? (
        <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-700">{error}</div>
      ) : !pkg ? (
        <div className="h-72 animate-pulse rounded-2xl bg-white" />
      ) : (
        <>
          {paymentMessage && <div className="mb-5 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-semibold text-emerald-800">{paymentMessage}</div>}
          <div className="mb-6 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-slate-400">Estado actual</p>
                <div className="mt-2"><StatusBadge status={pkg.status} /></div>
                <p className="mt-3 text-sm text-slate-500">Última actualización: {formatDate(pkg.updated_at)}</p>
              </div>
              <div className="text-left sm:text-right">
                <p className="text-sm text-slate-400">Ruta del envío</p>
                <p className="text-xl font-black">{pkg.origin_city} → {pkg.destination_city}</p>
                <p className="mt-1 text-xs font-semibold text-slate-500">{pkg.assigned_driver_id ? 'Repartidor asignado' : 'Asignación operativa pendiente'}</p>
              </div>
            </div>
            {pkg.requires_review && (
              <div className="mt-5 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
                <div className="flex gap-3">
                  <Icons.warning className="h-5 w-5 shrink-0" />
                  <div><b>Revisión especializada:</b> {pkg.review_reason || 'El equipo está verificando un caso que requiere intervención humana.'}</div>
                </div>
              </div>
            )}
          </div>

          <SectionCard title="Avance del proceso" description="Cada etapa se habilita solo cuando la anterior fue completada y registrada.">
            <WorkflowProgress status={pkg.status} />
          </SectionCard>

          <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard label="Clasificación" value={<span className="text-xl">{pkg.classification || 'Pendiente'}</span>} icon={Icons.package} tone="purple" />
            <MetricCard label="Canal" value={<span className="text-xl">{pkg.dispatch_channel || 'Pendiente'}</span>} icon={Icons.workflow} tone="cyan" />
            <MetricCard label="Distancia" value={pkg.distance_km ? `${pkg.distance_km} km` : 'Pendiente'} icon={Icons.route} tone="blue" />
            <MetricCard label="Tiempo estimado" value={<span className="text-xl">{pkg.estimated_time || 'Pendiente'}</span>} icon={Icons.clock} tone="amber" />
          </div>

          <div className="mt-6 grid gap-6 xl:grid-cols-[1.1fr_.9fr]">
            <SectionCard title="Timeline del paquete" description="Eventos registrados por agentes y personal autorizado.">
              <Timeline items={history} />
            </SectionCard>

            <div className="space-y-6">
              <SectionCard title="Costo y pago" description="La cotización inicial puede ajustarse después de validar físicamente el paquete.">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-2xl bg-slate-50 p-4"><p className="text-xs font-black uppercase text-slate-400">Cotización preliminar</p><p className="mt-1 text-2xl font-black">{currency(pkg.quoted_price_pen)}</p></div>
                  <div className="rounded-2xl bg-cyan-50 p-4"><p className="text-xs font-black uppercase text-cyan-700">Tarifa final</p><p className="mt-1 text-2xl font-black text-slate-950">{pkg.final_price_pen ? currency(pkg.final_price_pen) : 'Por confirmar'}</p></div>
                </div>
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 p-4">
                  <div><p className="text-xs font-black uppercase text-slate-400">Estado del pago</p><p className={`mt-1 font-black ${pkg.payment_status === 'Pagado' ? 'text-emerald-700' : 'text-amber-700'}`}>{pkg.payment_status || 'Pendiente'}</p>{pkg.payment_method && <p className="mt-1 text-xs text-slate-500">Método: {pkg.payment_method.replaceAll('_', ' ')}</p>}</div>
                  {pkg.final_price_pen && pkg.payment_status !== 'Pagado' && (
                    <div className="flex flex-wrap gap-2">
                      <button disabled={paying} onClick={() => pay('tarjeta_prueba')} className="btn-cyan">{paying ? 'Procesando...' : 'Pagar con tarjeta de prueba'}</button>
                      <button disabled={paying} onClick={() => pay('yape_simulado')} className="btn-secondary">Yape simulado</button>
                    </div>
                  )}
                </div>
                <p className="mt-3 text-xs leading-5 text-slate-500">Los pagos son simulados para el entorno académico y no generan cargos reales ni almacenan datos bancarios.</p>
              </SectionCard>

              <SectionCard title="Información del envío">
                <dl className="grid grid-cols-2 gap-x-4 gap-y-5 text-sm">
                  {[
                    ['Destinatario', pkg.recipient_name],
                    ['Teléfono', pkg.recipient_phone],
                    ['Dirección de origen', pkg.origin_address],
                    ['Dirección de destino', pkg.destination_address],
                    ['Peso real', `${pkg.weight} kg`],
                    ['Volumen', pkg.volume ? `${pkg.volume} cm³` : 'Pendiente'],
                    ['Contenido', pkg.content_type],
                    ['Prioridad', pkg.priority],
                    ['Fuente de ruta', pkg.route_source || 'Pendiente'],
                    ['Etapa automática', pkg.automation_stage || 'Pendiente'],
                  ].map(([key, value]) => (
                    <div key={key}>
                      <dt className="text-xs font-bold uppercase text-slate-400">{key}</dt>
                      <dd className="mt-1 font-semibold capitalize text-slate-700">{value || '—'}</dd>
                    </div>
                  ))}
                </dl>
              </SectionCard>

              <SectionCard title="Intentos de entrega" description={`${attempts.length} visita(s) registrada(s)`}>
                {attempts.length ? (
                  <div className="space-y-3">
                    {attempts.map((attempt) => (
                      <div key={attempt.id} className="rounded-xl border border-slate-200 p-3 text-sm">
                        <div className="flex items-center justify-between gap-2">
                          <b>Intento {attempt.attempt_number}</b>
                          <StatusBadge status={attempt.outcome} />
                        </div>
                        <p className="mt-2 text-slate-600">{attempt.receiver_name || attempt.failure_reason || 'Sin detalle'}</p>
                        {attempt.observation && <p className="mt-1 text-xs text-slate-500">{attempt.observation}</p>}
                        <p className="mt-2 text-xs text-slate-400">{formatDate(attempt.created_at)}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <EmptyState title="Aún no hay visitas" description="Los intentos aparecerán cuando el repartidor inicie la etapa de distribución." />
                )}
              </SectionCard>

              <SectionCard title="Ayuda sobre este envío">
                <div className="grid gap-3">
                  <Link href={`/cliente/chatbot?package=${pkg.code}`} className="btn-cyan"><Icons.chat className="h-4 w-4" />Consultar al asistente</Link>
                  <Link href={`/cliente/reclamos?package=${pkg.id}`} className="btn-secondary"><Icons.ticket className="h-4 w-4" />Registrar incidencia</Link>
                </div>
              </SectionCard>
            </div>
          </div>
        </>
      )}
    </DashboardShell>
  )
}
