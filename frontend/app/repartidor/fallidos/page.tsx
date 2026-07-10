'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import StatusBadge from '@/components/StatusBadge'
import EmptyState from '@/components/EmptyState'
import { Icons } from '@/components/icons'
import { api, DeliveryAttempt, Package } from '@/lib/api'

type Row = Package & { attempts?: DeliveryAttempt[] }

export default function Page() {
  const [rows, setRows] = useState<Row[]>([])
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number | null>(null)

  async function load() {
    const packages: Package[] = await api('/packages/my')
    const failed = packages.filter((item) => item.status === 'No entregado')
    const enriched = await Promise.all(failed.map(async (item) => ({
      ...item,
      attempts: await api(`/packages/${item.id}/delivery-attempts`).catch(() => []),
    })))
    setRows(enriched)
  }

  useEffect(() => { load().catch((e: Error) => setError(e.message)) }, [])

  async function retry(pkg: Row) {
    setBusy(pkg.id)
    setMessage('')
    setError('')
    try {
      await api(`/packages/${pkg.id}/retry-delivery`, {
        method: 'POST',
        body: JSON.stringify({ observation: `Reintento autorizado desde la cola del repartidor para ${pkg.code}.` }),
      })
      setMessage(`${pkg.code} volvió a “En ruta” y el cliente fue notificado.`)
      await load()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setBusy(null)
    }
  }

  return (
    <DashboardShell title="Intentos fallidos" subtitle="Reprograma entregas dentro del límite operativo y conserva la trazabilidad de cada visita.">
      {message && <div className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-semibold text-emerald-800">{message}</div>}
      {error && <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>}
      <SectionCard title={`${rows.length} paquetes pendientes de decisión`} description="Cuando se alcanza el máximo de intentos, el paquete debe retornar al almacén mediante un operador o administrador.">
        {!rows.length ? (
          <EmptyState title="Sin intentos fallidos pendientes" description="Las visitas no completadas aparecerán aquí para reprogramación." />
        ) : (
          <div className="space-y-4">
            {rows.map((pkg) => {
              const attempts = pkg.attempts || []
              const last = attempts.at(-1)
              return (
                <div key={pkg.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="text-lg font-black text-sky-700">{pkg.code}</p>
                        <StatusBadge status={pkg.status} />
                        <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-bold text-slate-600">{attempts.length} intento(s)</span>
                      </div>
                      <p className="mt-2 font-semibold text-slate-700">{pkg.destination_address}, {pkg.destination_city}</p>
                      <p className="mt-1 text-sm text-slate-500">{pkg.recipient_name} · {pkg.recipient_phone}</p>
                      <div className="mt-3 rounded-xl bg-red-50 p-3 text-sm text-red-800">
                        <b>Último motivo:</b> {last?.failure_reason || 'No registrado'}
                        {last?.observation && <span> · {last.observation}</span>}
                      </div>
                    </div>
                    <div className="flex shrink-0 flex-col gap-2 sm:flex-row lg:flex-col xl:flex-row">
                      <Link href={`/paquetes/${pkg.id}`} className="btn-secondary"><Icons.eye className="h-4 w-4" />Ver historial</Link>
                      <button disabled={busy === pkg.id} onClick={() => retry(pkg)} className="btn-cyan disabled:opacity-60">
                        <Icons.route className="h-4 w-4" />{busy === pkg.id ? 'Procesando…' : 'Programar reintento'}
                      </button>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </SectionCard>
    </DashboardShell>
  )
}
