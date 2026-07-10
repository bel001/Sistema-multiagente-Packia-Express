'use client'

import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import DashboardShell from '@/components/DashboardShell'
import PackageTable from '@/components/PackageTable'
import SectionCard from '@/components/SectionCard'
import { Icons } from '@/components/icons'
import { api, Package } from '@/lib/api'

export default function Page() {
  const [packages, setPackages] = useState<Package[]>([])
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('Todos')
  const [canceling, setCanceling] = useState<Package | null>(null)
  const [reason, setReason] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function load() { setPackages(await api('/packages/my')) }
  useEffect(() => { load() }, [])

  const statuses = ['Todos', ...Array.from(new Set(packages.map((item) => item.status)))]
  const filtered = useMemo(() => packages.filter((item) =>
    (status === 'Todos' || item.status === status) &&
    `${item.code} ${item.origin_city} ${item.destination_city}`.toLowerCase().includes(query.toLowerCase())
  ), [packages, query, status])

  async function confirmCancel() {
    if (!canceling || reason.trim().length < 5) {
      setError('Explica brevemente el motivo de cancelación.')
      return
    }
    setError('')
    try {
      await api(`/packages/${canceling.id}/cancel`, { method: 'POST', body: JSON.stringify({ reason }) })
      setMessage(`${canceling.code} fue cancelado antes de la recepción física.`)
      setCanceling(null)
      setReason('')
      await load()
    } catch (e: any) { setError(e.message) }
  }

  return (
    <DashboardShell title="Mis paquetes" subtitle="Busca, filtra y gestiona tus envíos según la etapa en la que se encuentran." actions={<Link href="/cliente/crear-envio" className="btn-cyan"><Icons.plusBox className="h-4 w-4" />Crear envío</Link>}>
      {message && <div className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-semibold text-emerald-800">{message}</div>}
      <SectionCard
        title={`${filtered.length} envíos encontrados`}
        description="La información se actualiza con cada evento operativo. Solo los envíos aún no recepcionados pueden cancelarse."
        actions={(
          <div className="flex flex-wrap gap-2">
            <div className="relative"><Icons.search className="absolute left-3 top-3 h-4 w-4 text-slate-400" /><input className="field w-64 pl-9" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Código, origen o destino" /></div>
            <select className="field w-48" value={status} onChange={(e) => setStatus(e.target.value)}>{statuses.map((item) => <option key={item}>{item}</option>)}</select>
          </div>
        )}
      >
        <PackageTable
          packages={filtered}
          detailBase="/cliente/paquetes"
          action={(pkg) => (
            <div className="flex justify-end gap-2">
              <Link href={`/cliente/paquetes/${pkg.id}`} className="btn-secondary"><Icons.eye className="h-4 w-4" />Detalle</Link>
              {pkg.status === 'Registrado' && <button onClick={() => { setCanceling(pkg); setError('') }} className="rounded-xl border border-red-200 px-3 py-2 text-xs font-bold text-red-700 hover:bg-red-50">Cancelar</button>}
            </div>
          )}
        />
      </SectionCard>

      {canceling && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/55 p-4 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-4">
              <div><p className="text-xs font-bold uppercase tracking-wider text-red-500">Cancelación de solicitud</p><h2 className="mt-1 text-2xl font-black">{canceling.code}</h2></div>
              <button onClick={() => setCanceling(null)} className="text-2xl text-slate-400">×</button>
            </div>
            <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm leading-6 text-amber-900">La cancelación es definitiva y solo está disponible antes de que el almacén confirme la recepción física.</div>
            {error && <div className="mt-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}
            <label className="mt-5 block"><span className="label">Motivo *</span><textarea className="field min-h-28" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Indica por qué deseas cancelar la solicitud" /></label>
            <div className="mt-6 flex justify-end gap-3"><button onClick={() => setCanceling(null)} className="btn-secondary">Volver</button><button onClick={confirmCancel} className="rounded-xl bg-red-600 px-4 py-2.5 text-sm font-bold text-white hover:bg-red-700">Confirmar cancelación</button></div>
          </div>
        </div>
      )}
    </DashboardShell>
  )
}
