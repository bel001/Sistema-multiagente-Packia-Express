'use client'

import { useEffect, useMemo, useState } from 'react'
import { useParams, useRouter } from 'next/navigation'
import Link from 'next/link'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import StatusBadge from '@/components/StatusBadge'
import EmptyState from '@/components/EmptyState'
import { Icons } from '@/components/icons'
import { api, DeliveryAttempt, formatDate, Package } from '@/lib/api'

const reasons = ['Cliente ausente', 'Dirección incorrecta', 'Paquete rechazado', 'Zona no accesible', 'Otro']

export default function Page() {
  const params = useParams<{ id: string }>()
  const router = useRouter()
  const [pkg, setPkg] = useState<Package | null>(null)
  const [attempts, setAttempts] = useState<DeliveryAttempt[]>([])
  const [delivered, setDelivered] = useState(true)
  const [form, setForm] = useState({ receiver_name: '', failure_reason: 'Cliente ausente', observation: '', evidence_reference: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [done, setDone] = useState(false)

  useEffect(() => {
    Promise.all([
      api(`/packages/${params.id}`),
      api(`/packages/${params.id}/delivery-attempts`).catch(() => []),
    ])
      .then(([packageData, attemptData]) => {
        setPkg(packageData)
        setAttempts(attemptData)
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [params.id])

  const nextAttempt = useMemo(() => attempts.length + 1, [attempts])
  const canConfirm = pkg?.status === 'En ruta'

  async function submit() {
    if (!pkg || !canConfirm) return
    setError('')
    if (delivered && !form.receiver_name.trim()) {
      setError('Indica el nombre de quien recibió el paquete.')
      return
    }
    if (!delivered && !form.failure_reason.trim()) {
      setError('Selecciona el motivo del intento fallido.')
      return
    }
    setSaving(true)
    try {
      await api(`/packages/${params.id}/delivery`, {
        method: 'POST',
        body: JSON.stringify({ delivered, ...form }),
      })
      setDone(true)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <DashboardShell
      title="Resultado de la visita"
      subtitle="Registra una entrega o intento fallido con evidencia y trazabilidad operativa."
      actions={<Link href="/repartidor/ruta" className="btn-secondary">Volver a mi ruta</Link>}
    >
      {loading ? (
        <div className="h-72 animate-pulse rounded-3xl bg-white" />
      ) : error && !pkg ? (
        <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-700">{error}</div>
      ) : done ? (
        <div className="mx-auto max-w-xl rounded-3xl border border-emerald-200 bg-white p-8 text-center shadow-sm">
          <div className="mx-auto grid h-16 w-16 place-items-center rounded-full bg-emerald-50 text-emerald-600"><Icons.check className="h-8 w-8" /></div>
          <h2 className="mt-5 text-2xl font-black">Resultado registrado</h2>
          <p className="mt-2 text-slate-500">El intento, el estado y la notificación al cliente quedaron registrados.</p>
          <div className="mt-6 flex flex-col justify-center gap-3 sm:flex-row">
            <button onClick={() => router.push('/repartidor/entregas')} className="btn-primary">Ver entregas pendientes</button>
            <button onClick={() => router.push('/repartidor/historial')} className="btn-secondary">Ver historial</button>
          </div>
        </div>
      ) : !pkg ? (
        <EmptyState title="Paquete no disponible" description="No fue posible cargar la asignación." />
      ) : (
        <div className="mx-auto grid max-w-6xl gap-6 xl:grid-cols-[.78fr_1.22fr]">
          <div className="space-y-6">
            <SectionCard title="Resumen de la entrega" description={`Intento operativo N.° ${nextAttempt}`}>
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-2xl font-black">{pkg.code}</p>
                  <p className="mt-1 text-sm font-semibold text-slate-500">{pkg.origin_city} → {pkg.destination_city}</p>
                </div>
                <StatusBadge status={pkg.status} />
              </div>
              <div className="mt-6 grid gap-4 text-sm sm:grid-cols-2 xl:grid-cols-1">
                {[
                  ['Destinatario', pkg.recipient_name],
                  ['Teléfono', pkg.recipient_phone],
                  ['Dirección', pkg.destination_address],
                  ['Ciudad', pkg.destination_city],
                  ['Prioridad', pkg.priority],
                  ['Intentos previos', String(attempts.length)],
                ].map(([key, value]) => (
                  <div key={key} className="rounded-xl bg-slate-50 p-3">
                    <p className="text-xs font-bold uppercase tracking-wide text-slate-400">{key}</p>
                    <p className="mt-1 font-bold capitalize text-slate-800">{value || '—'}</p>
                  </div>
                ))}
              </div>
            </SectionCard>

            <SectionCard title="Intentos anteriores" description="Registro inalterable de visitas realizadas.">
              {attempts.length ? (
                <div className="space-y-3">
                  {attempts.map((attempt) => (
                    <div key={attempt.id} className="rounded-xl border border-slate-200 p-3 text-sm">
                      <div className="flex items-center justify-between gap-3">
                        <p className="font-black">Intento {attempt.attempt_number}</p>
                        <StatusBadge status={attempt.outcome} />
                      </div>
                      <p className="mt-2 text-slate-600">{attempt.receiver_name || attempt.failure_reason || 'Sin detalle'}</p>
                      {attempt.observation && <p className="mt-1 text-xs text-slate-500">{attempt.observation}</p>}
                      <p className="mt-2 text-xs text-slate-400">{formatDate(attempt.created_at)}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500">Aún no se registraron intentos.</p>
              )}
            </SectionCard>
          </div>

          <SectionCard title="Confirmación de visita" description="La acción solo está habilitada cuando el paquete se encuentra en ruta.">
            {!canConfirm ? (
              <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5">
                <div className="flex gap-3">
                  <Icons.warning className="mt-0.5 h-6 w-6 shrink-0 text-amber-700" />
                  <div>
                    <p className="font-black text-amber-900">La visita no puede cerrarse todavía</p>
                    <p className="mt-1 text-sm leading-6 text-amber-800">El paquete está en estado <b>{pkg.status}</b>. Primero debe iniciarse la ruta desde la vista “Ruta del día”.</p>
                    <Link href="/repartidor/ruta" className="btn-primary mt-4">Ir a Ruta del día</Link>
                  </div>
                </div>
              </div>
            ) : (
              <>
                {error && <div className="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</div>}
                <div className="grid grid-cols-2 gap-3">
                  <button type="button" onClick={() => setDelivered(true)} className={`rounded-2xl border p-5 text-left transition ${delivered ? 'border-emerald-400 bg-emerald-50 ring-2 ring-emerald-100' : 'border-slate-200 hover:border-slate-300'}`}>
                    <Icons.check className="h-6 w-6 text-emerald-600" />
                    <p className="mt-3 font-black">Entregado</p>
                    <p className="mt-1 text-xs leading-5 text-slate-500">El destinatario o una persona autorizada recibió el paquete.</p>
                  </button>
                  <button type="button" onClick={() => setDelivered(false)} className={`rounded-2xl border p-5 text-left transition ${!delivered ? 'border-red-400 bg-red-50 ring-2 ring-red-100' : 'border-slate-200 hover:border-slate-300'}`}>
                    <Icons.x className="h-6 w-6 text-red-600" />
                    <p className="mt-3 font-black">No entregado</p>
                    <p className="mt-1 text-xs leading-5 text-slate-500">La visita se registra y el paquete pasa a reprogramación.</p>
                  </button>
                </div>

                <div className="mt-6 space-y-4">
                  {delivered ? (
                    <label>
                      <span className="label">Nombre de quien recibió *</span>
                      <input className="field" value={form.receiver_name} onChange={(e) => setForm({ ...form, receiver_name: e.target.value })} placeholder="Nombre y apellido" />
                    </label>
                  ) : (
                    <label>
                      <span className="label">Motivo del intento fallido *</span>
                      <select className="field" value={form.failure_reason} onChange={(e) => setForm({ ...form, failure_reason: e.target.value })}>
                        {reasons.map((reason) => <option key={reason}>{reason}</option>)}
                      </select>
                    </label>
                  )}
                  <label>
                    <span className="label">Observación de la visita</span>
                    <textarea className="field min-h-28" value={form.observation} onChange={(e) => setForm({ ...form, observation: e.target.value })} placeholder="Referencia del domicilio, condición del paquete o detalle relevante" />
                  </label>
                  <label>
                    <span className="label">Referencia de evidencia</span>
                    <input className="field" value={form.evidence_reference} onChange={(e) => setForm({ ...form, evidence_reference: e.target.value })} placeholder="Código o nombre del archivo de evidencia" />
                    <span className="mt-1 block text-xs text-slate-400">La referencia queda asociada al intento para auditoría.</span>
                  </label>
                  <button disabled={saving} onClick={submit} className={`w-full disabled:cursor-not-allowed disabled:opacity-60 ${delivered ? 'btn-cyan' : 'inline-flex items-center justify-center rounded-xl bg-red-600 px-4 py-3 font-bold text-white hover:bg-red-700'}`}>
                    {saving ? 'Registrando…' : `Confirmar ${delivered ? 'entrega' : 'intento fallido'}`}
                  </button>
                </div>
              </>
            )}
          </SectionCard>
        </div>
      )}
    </DashboardShell>
  )
}
