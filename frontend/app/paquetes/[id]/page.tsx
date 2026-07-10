'use client'

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import DashboardShell from '@/components/DashboardShell'
import MetricCard from '@/components/MetricCard'
import SectionCard from '@/components/SectionCard'
import StatusBadge from '@/components/StatusBadge'
import Timeline from '@/components/Timeline'
import WorkflowProgress from '@/components/WorkflowProgress'
import EmptyState from '@/components/EmptyState'
import { Icons } from '@/components/icons'
import { api, AutomationRun, DeliveryAttempt, formatDate, Package } from '@/lib/api'

export default function Page() {
  const params = useParams<{ id: string }>()
  const [pkg, setPkg] = useState<Package | null>(null)
  const [timeline, setTimeline] = useState<any[]>([])
  const [logs, setLogs] = useState<any[]>([])
  const [runs, setRuns] = useState<AutomationRun[]>([])
  const [attempts, setAttempts] = useState<DeliveryAttempt[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([
      api(`/packages/${params.id}`),
      api(`/packages/${params.id}/timeline`),
      api(`/automation/logs/${params.id}`).catch(() => []),
      api('/automation/runs').catch(() => []),
      api(`/packages/${params.id}/delivery-attempts`).catch(() => []),
    ])
      .then(([packageData, timelineData, logData, runData, attemptData]) => {
        setPkg(packageData)
        setTimeline(timelineData)
        setLogs(logData)
        setRuns((runData as AutomationRun[]).filter((run) => run.package_id === Number(params.id)))
        setAttempts(attemptData)
      })
      .catch((e: Error) => setError(e.message))
  }, [params.id])

  return (
    <DashboardShell title={pkg ? `Detalle operativo · ${pkg.code}` : 'Detalle del paquete'} subtitle="Estado, decisiones, automatizaciones y evidencia operativa en una sola vista.">
      {error ? (
        <div className="rounded-xl bg-red-50 p-4 text-red-700">{error}</div>
      ) : !pkg ? (
        <div className="h-72 animate-pulse rounded-2xl bg-white" />
      ) : (
        <>
          <div className="mb-6 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-slate-400">Estado actual</p>
                <div className="mt-2"><StatusBadge status={pkg.status} /></div>
              </div>
              <div className="text-left sm:text-right">
                <p className="text-sm text-slate-400">Ruta operativa</p>
                <p className="text-xl font-black">{pkg.origin_city} → {pkg.destination_city}</p>
                <p className="text-xs text-slate-400">Actualizado {formatDate(pkg.updated_at)}</p>
              </div>
            </div>
            {pkg.requires_review && <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"><b>Revisión humana activa:</b> {pkg.review_reason}</div>}
          </div>

          <SectionCard title="Flujo de negocio" description="La máquina de estados impide saltos no autorizados entre etapas.">
            <WorkflowProgress status={pkg.status} />
          </SectionCard>

          <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard label="Clasificación" value={<span className="text-xl">{pkg.classification || 'Pendiente'}</span>} icon={Icons.package} tone="purple" />
            <MetricCard label="Canal" value={<span className="text-xl">{pkg.dispatch_channel || 'Pendiente'}</span>} icon={Icons.workflow} tone="cyan" />
            <MetricCard label="Distancia" value={pkg.distance_km ? `${pkg.distance_km} km` : 'Pendiente'} icon={Icons.route} tone="blue" />
            <MetricCard label="Tiempo estimado" value={<span className="text-xl">{pkg.estimated_time || 'Pendiente'}</span>} icon={Icons.clock} tone="amber" />
          </div>

          <div className="mt-6 grid gap-6 xl:grid-cols-[1.05fr_.95fr]">
            <div className="space-y-6">
              <SectionCard title="Timeline operativo" description="Eventos funcionales en orden cronológico.">
                <Timeline items={timeline} />
              </SectionCard>
              <SectionCard title="Ejecuciones persistentes" description={`${runs.length} corrida(s) del orquestador`}>
                {runs.length ? (
                  <div className="space-y-3">
                    {runs.map((run) => (
                      <div key={run.id} className="rounded-xl border border-slate-200 p-4 text-sm">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <p className="font-black">Run #{run.id} · {run.thread_id}</p>
                          <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${run.status === 'completed' ? 'bg-emerald-50 text-emerald-700' : run.status === 'paused' ? 'bg-amber-50 text-amber-700' : 'bg-slate-100 text-slate-600'}`}>{run.status}</span>
                        </div>
                        <p className="mt-2 text-slate-600">Etapa guardada: <b>{run.current_stage || '—'}</b></p>
                        <p className="mt-1 text-xs text-slate-400">Inicio: {formatDate(run.started_at)} · Fin: {formatDate(run.completed_at)}</p>
                      </div>
                    ))}
                  </div>
                ) : <EmptyState title="Sin ejecuciones" description="La automatización aún no se ejecutó o tu rol no puede consultar esta evidencia." />}
              </SectionCard>
            </div>

            <div className="space-y-6">
              <SectionCard title="Ficha del paquete">
                <dl className="grid grid-cols-2 gap-5 text-sm">
                  {[
                    ['Destinatario', pkg.recipient_name],
                    ['Teléfono', pkg.recipient_phone],
                    ['Dirección origen', pkg.origin_address],
                    ['Dirección destino', pkg.destination_address],
                    ['Peso', `${pkg.weight} kg`],
                    ['Dimensiones', `${pkg.length} × ${pkg.width} × ${pkg.height} cm`],
                    ['Volumen', pkg.volume ? `${pkg.volume} cm³` : 'Pendiente'],
                    ['Contenido', pkg.content_type],
                    ['Prioridad', pkg.priority],
                    ['Fuente ruta', pkg.route_source || 'Pendiente'],
                    ['Repartidor', pkg.assigned_driver_id ? `Usuario #${pkg.assigned_driver_id}` : 'Sin asignar'],
                    ['Etapa automática', pkg.automation_stage || 'Pendiente'],
                  ].map(([key, value]) => (
                    <div key={key}>
                      <dt className="text-xs font-bold uppercase text-slate-400">{key}</dt>
                      <dd className="mt-1 font-semibold capitalize text-slate-700">{value || '—'}</dd>
                    </div>
                  ))}
                </dl>
              </SectionCard>

              <SectionCard title="Intentos de entrega" description={`${attempts.length} registro(s)`}>
                {attempts.length ? attempts.map((attempt) => (
                  <div key={attempt.id} className="mb-3 rounded-xl border border-slate-200 p-3 text-sm last:mb-0">
                    <div className="flex items-center justify-between gap-2"><b>Intento {attempt.attempt_number}</b><StatusBadge status={attempt.outcome} /></div>
                    <p className="mt-2 text-slate-600">{attempt.receiver_name || attempt.failure_reason || 'Sin detalle'}</p>
                    <p className="mt-1 text-xs text-slate-400">{formatDate(attempt.created_at)}</p>
                  </div>
                )) : <p className="text-sm text-slate-500">Sin intentos registrados.</p>}
              </SectionCard>

              <SectionCard title="Logs multiagente" description={`${logs.length} registros asociados`}>
                {logs.length ? (
                  <div className="space-y-2">
                    {logs.slice(0, 16).map((log) => (
                      <details key={log.id} className="rounded-xl border border-slate-100 p-3">
                        <summary className="cursor-pointer text-sm font-bold">{log.agent_name} · {log.duration_ms} ms</summary>
                        <pre className="mt-3 overflow-auto rounded-xl bg-slate-950 p-3 text-xs text-slate-200">{JSON.stringify({ input: log.input_json, output: log.output_json }, null, 2)}</pre>
                      </details>
                    ))}
                  </div>
                ) : <EmptyState title="Logs no disponibles" description="Tu rol no tiene acceso técnico o aún no se ejecutaron agentes." />}
              </SectionCard>
            </div>
          </div>
        </>
      )}
    </DashboardShell>
  )
}
