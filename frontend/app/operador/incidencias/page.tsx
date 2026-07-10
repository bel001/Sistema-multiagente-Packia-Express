'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import StatusBadge from '@/components/StatusBadge'
import EmptyState from '@/components/EmptyState'
import { Icons } from '@/components/icons'
import { api, Package, Ticket, formatDate } from '@/lib/api'

export default function Page() {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [failed, setFailed] = useState<Package[]>([])
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number | null>(null)

  async function load() {
    const [ticketRows, packages] = await Promise.all([api('/tickets/operational'), api('/packages/my')])
    setTickets(ticketRows)
    setFailed((packages as Package[]).filter((item) => item.status === 'No entregado'))
  }

  useEffect(() => { load().catch((e: Error) => setError(e.message)) }, [])

  async function updateTicket(id: number, status: string) {
    await api(`/tickets/${id}`, { method: 'PUT', body: JSON.stringify({ status }) })
    await load()
  }

  async function returnToWarehouse(pkg: Package) {
    setBusy(pkg.id)
    setMessage('')
    setError('')
    try {
      await api(`/packages/${pkg.id}/return-to-warehouse`, {
        method: 'POST',
        body: JSON.stringify({ observation: 'Retorno operativo autorizado para evaluación, corrección de datos o coordinación con el cliente.' }),
      })
      setMessage(`${pkg.code} fue registrado como devuelto a almacén y el cliente recibió una notificación.`)
      await load()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setBusy(null)
    }
  }

  return (
    <DashboardShell title="Incidencias y logística inversa" subtitle="Atiende reclamos y controla paquetes que regresan al almacén tras una entrega no completada.">
      {message && <div className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-semibold text-emerald-800">{message}</div>}
      {error && <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>}

      <div className="grid gap-6 xl:grid-cols-[.95fr_1.05fr]">
        <SectionCard title={`Logística inversa · ${failed.length}`} description="El retorno cierra la asignación de reparto y devuelve el paquete a control de almacén.">
          {failed.length ? (
            <div className="space-y-3">
              {failed.map((pkg) => (
                <div key={pkg.id} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <div className="flex flex-wrap items-center gap-2"><p className="font-black text-sky-700">{pkg.code}</p><StatusBadge status={pkg.status} /></div>
                      <p className="mt-2 text-sm font-semibold text-slate-700">{pkg.destination_address}, {pkg.destination_city}</p>
                      <p className="mt-1 text-xs text-slate-500">{pkg.recipient_name} · Repartidor #{pkg.assigned_driver_id || '—'}</p>
                    </div>
                    <div className="flex shrink-0 flex-wrap gap-2">
                      <Link href={`/paquetes/${pkg.id}`} className="btn-secondary"><Icons.eye className="h-4 w-4" />Ver detalle</Link>
                      <button disabled={busy === pkg.id} onClick={() => returnToWarehouse(pkg)} className="btn-primary disabled:opacity-60"><Icons.inbox className="h-4 w-4" />{busy === pkg.id ? 'Procesando…' : 'Retornar a almacén'}</button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : <EmptyState title="Sin devoluciones pendientes" description="Los paquetes no entregados aparecerán aquí cuando requieran retorno a almacén." />}
        </SectionCard>

        <SectionCard title={`Tickets operativos · ${tickets.length}`} description="Prioriza los estados Abierto y En revisión.">
          {tickets.length ? (
            <div className="space-y-3">
              {tickets.map((ticket) => (
                <div key={ticket.id} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                    <div>
                      <div className="flex items-center gap-2"><p className="font-black">#{ticket.id} · {ticket.reason}</p><StatusBadge status={ticket.status} /></div>
                      <p className="mt-2 text-sm leading-6 text-slate-500">{ticket.description}</p>
                      <p className="mt-2 text-xs text-slate-400">Paquete: {ticket.package_id || 'Consulta general'} · {formatDate(ticket.created_at)}</p>
                    </div>
                    <select value={ticket.status} onChange={(e) => updateTicket(ticket.id, e.target.value)} className="field w-44">
                      <option>Abierto</option><option>En revisión</option><option>Resuelto</option><option>Cerrado</option>
                    </select>
                  </div>
                </div>
              ))}
            </div>
          ) : <EmptyState title="Sin incidencias" description="No hay tickets operativos pendientes." />}
        </SectionCard>
      </div>
    </DashboardShell>
  )
}
