'use client'

import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import { Icons } from '@/components/icons'
import { api, currency, Package } from '@/lib/api'

const cities = ['Lima', 'Trujillo', 'Chiclayo', 'Piura', 'Arequipa', 'Cusco', 'Cajamarca', 'Huancayo']
const initial = {
  recipient_name: '', recipient_phone: '', origin_address: '', origin_city: 'Trujillo',
  destination_address: '', destination_city: 'Lima', weight: 1, length: 10, width: 10,
  height: 10, priority: 'normal', content_type: 'General',
}

type Quote = {
  volume_cm3: number; volumetric_weight_kg: number; billable_weight_kg: number;
  estimated_distance_km: number; estimated_time: string; route_source: string;
  base_price_pen: number; weight_charge_pen: number; distance_charge_pen: number;
  special_handling_pen: number; special_handling_reason: string; priority_surcharge_pen: number;
  total_pen: number; disclaimer: string;
}

export default function Page() {
  const [step, setStep] = useState(1)
  const [form, setForm] = useState(initial)
  const [created, setCreated] = useState<Package | null>(null)
  const [quote, setQuote] = useState<Quote | null>(null)
  const [quoteLoading, setQuoteLoading] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const volume = useMemo(() => Number(form.length) * Number(form.width) * Number(form.height), [form])
  const classification = volume < 5000 ? 'Paquete pequeño' : volume < 20000 ? 'Paquete mediano' : 'Paquete grande'
  const steps = ['Destinatario', 'Origen', 'Paquete', 'Servicio', 'Confirmación']

  function field(key: string, value: any) {
    setForm((current) => ({ ...current, [key]: value }))
    setQuote(null)
  }

  async function loadQuote() {
    setQuoteLoading(true)
    setError('')
    try {
      const result = await api('/packages/quote', {
        method: 'POST',
        body: JSON.stringify({
          origin_city: form.origin_city,
          destination_city: form.destination_city,
          weight: form.weight,
          length: form.length,
          width: form.width,
          height: form.height,
          priority: form.priority,
          content_type: form.content_type,
        }),
      })
      setQuote(result)
    } catch (e: any) {
      setError(`No se pudo calcular la cotización: ${e.message}`)
    } finally {
      setQuoteLoading(false)
    }
  }

  useEffect(() => {
    if (step === 5 && !quote && !quoteLoading) loadQuote()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [step])

  function next() {
    setError('')
    if (step === 1 && (!form.recipient_name || form.recipient_phone.length < 7 || !form.destination_address)) {
      setError('Completa los datos del destinatario.')
      return
    }
    if (step === 2 && !form.origin_address) {
      setError('Completa la dirección de origen.')
      return
    }
    if (step === 3 && [form.weight, form.length, form.width, form.height].some((value) => Number(value) <= 0)) {
      setError('El peso y todas las dimensiones deben ser mayores a cero.')
      return
    }
    setStep((current) => Math.min(5, current + 1))
  }

  async function submit() {
    setLoading(true)
    setError('')
    try {
      const result = await api('/packages', { method: 'POST', body: JSON.stringify(form) })
      setCreated(result)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  if (created) {
    return (
      <DashboardShell title="Envío registrado" subtitle="La solicitud, su cotización y el primer evento del timeline fueron guardados.">
        <div className="mx-auto max-w-2xl rounded-3xl border border-emerald-200 bg-white p-8 text-center shadow-lg">
          <div className="mx-auto grid h-20 w-20 place-items-center rounded-full bg-emerald-50 text-emerald-600"><Icons.check className="h-10 w-10" /></div>
          <p className="mt-6 text-sm font-black uppercase tracking-wider text-emerald-600">Registro completado</p>
          <h2 className="mt-2 text-4xl font-black text-[#081126]">{created.code}</h2>
          <p className="mx-auto mt-3 max-w-md text-slate-500">Guarda este código. El operador confirmará las mediciones físicas antes de fijar la tarifa final.</p>
          <div className="mt-6 rounded-2xl border border-cyan-100 bg-cyan-50 p-5 text-left">
            <p className="text-xs font-black uppercase tracking-wider text-cyan-700">Cotización preliminar</p>
            <p className="mt-1 text-3xl font-black text-slate-950">{currency(created.quoted_price_pen)}</p>
            <p className="mt-2 text-sm text-slate-600">Estado de pago: <b>{created.payment_status}</b></p>
            <p className="mt-1 text-xs leading-5 text-slate-500">El pago se habilita después de que el almacén valide peso, dimensiones y contenido. Si existen diferencias, el sistema recalcula el importe.</p>
          </div>
          <div className="mt-7 grid gap-3 sm:grid-cols-2">
            <Link href={`/cliente/paquetes/${created.id}`} className="btn-primary">Ver costo, detalle y timeline</Link>
            <button onClick={() => { setCreated(null); setForm(initial); setStep(1); setQuote(null) }} className="btn-secondary">Registrar otro envío</button>
          </div>
        </div>
      </DashboardShell>
    )
  }

  return (
    <DashboardShell title="Crear nuevo envío" subtitle="Completa los datos por etapas. Antes de confirmar verás el costo estimado.">
      <div className="mx-auto max-w-5xl">
        <div className="mb-6 grid grid-cols-5 gap-2">
          {steps.map((label, index) => (
            <div key={label} className="text-center">
              <div className={`mx-auto grid h-9 w-9 place-items-center rounded-full text-sm font-black ${step > index + 1 ? 'bg-emerald-500 text-white' : step === index + 1 ? 'bg-[#081126] text-cyan-300' : 'bg-slate-200 text-slate-500'}`}>{step > index + 1 ? '✓' : index + 1}</div>
              <p className={`mt-2 hidden text-xs font-bold sm:block ${step === index + 1 ? 'text-[#081126]' : 'text-slate-400'}`}>{label}</p>
            </div>
          ))}
        </div>

        <SectionCard title={`Paso ${step} de 5 · ${steps[step - 1]}`} description="Los datos declarados serán contrastados físicamente por el operador de almacén.">
          {error && <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-semibold text-red-700">{error}</div>}

          {step === 1 && (
            <div className="grid gap-5 sm:grid-cols-2">
              <label><span className="label">Nombre del destinatario</span><input className="field" value={form.recipient_name} onChange={(e) => field('recipient_name', e.target.value)} placeholder="Ej. María Torres" /></label>
              <label><span className="label">Teléfono del destinatario</span><input className="field" value={form.recipient_phone} onChange={(e) => field('recipient_phone', e.target.value)} placeholder="987 654 321" /></label>
              <label className="sm:col-span-2"><span className="label">Dirección de destino</span><input className="field" value={form.destination_address} onChange={(e) => field('destination_address', e.target.value)} placeholder="Calle, número y referencia" /></label>
              <label><span className="label">Ciudad de destino</span><select className="field" value={form.destination_city} onChange={(e) => field('destination_city', e.target.value)}>{cities.map((city) => <option key={city}>{city}</option>)}</select></label>
            </div>
          )}

          {step === 2 && (
            <div className="grid gap-5 sm:grid-cols-2">
              <label className="sm:col-span-2"><span className="label">Dirección de origen</span><input className="field" value={form.origin_address} onChange={(e) => field('origin_address', e.target.value)} placeholder="Dirección de recojo o agencia" /></label>
              <label><span className="label">Ciudad de origen</span><select className="field" value={form.origin_city} onChange={(e) => field('origin_city', e.target.value)}>{cities.map((city) => <option key={city}>{city}</option>)}</select></label>
              <div className="rounded-2xl bg-cyan-50 p-4 text-sm text-cyan-900"><b>Importante:</b> esta información se usa para calcular la distancia, el tiempo estimado y el componente de ruta de la tarifa.</div>
            </div>
          )}

          {step === 3 && (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {([['weight', 'Peso (kg)'], ['length', 'Largo (cm)'], ['width', 'Ancho (cm)'], ['height', 'Alto (cm)']] as const).map(([key, label]) => (
                <label key={key}><span className="label">{label}</span><input type="number" min="0.1" step="0.1" className="field" value={form[key]} onChange={(e) => field(key, Number(e.target.value))} /></label>
              ))}
              <label className="sm:col-span-2"><span className="label">Tipo de contenido</span><select className="field" value={form.content_type} onChange={(e) => field('content_type', e.target.value)}>{['General', 'Documento', 'Frágil', 'Tecnología', 'Ropa', 'Alimentos no perecibles'].map((item) => <option key={item}>{item}</option>)}</select></label>
              <div className="rounded-2xl bg-slate-50 p-4 sm:col-span-2"><p className="text-xs font-bold uppercase text-slate-400">Cálculo preliminar</p><p className="mt-1 text-2xl font-black">{volume.toLocaleString()} cm³</p><p className="text-sm text-slate-500">{classification}</p></div>
            </div>
          )}

          {step === 4 && (
            <div className="grid gap-5 sm:grid-cols-2">
              <button onClick={() => field('priority', 'normal')} className={`rounded-2xl border p-5 text-left ${form.priority === 'normal' ? 'border-cyan-400 bg-cyan-50 ring-2 ring-cyan-100' : 'border-slate-200'}`}><p className="font-black">Servicio normal</p><p className="mt-1 text-sm text-slate-500">Canal regular y tarifa sin recargo por urgencia.</p></button>
              <button onClick={() => field('priority', 'urgente')} className={`rounded-2xl border p-5 text-left ${form.priority === 'urgente' ? 'border-orange-400 bg-orange-50 ring-2 ring-orange-100' : 'border-slate-200'}`}><p className="font-black">Servicio urgente</p><p className="mt-1 text-sm text-slate-500">Priorización operativa con recargo configurable.</p></button>
              <div className="sm:col-span-2 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"><b>Control inteligente:</b> el costo considera peso facturable, distancia, prioridad y manejo especial. Los paquetes críticos también pueden pasar a revisión humana.</div>
            </div>
          )}

          {step === 5 && (
            <div className="grid gap-6 lg:grid-cols-[1fr_.8fr]">
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4 rounded-2xl bg-slate-50 p-5 text-sm">
                  {[['Destinatario', form.recipient_name], ['Teléfono', form.recipient_phone], ['Ruta', `${form.origin_city} → ${form.destination_city}`], ['Prioridad', form.priority], ['Contenido', form.content_type], ['Volumen', `${volume.toLocaleString()} cm³`]].map(([key, value]) => <div key={key}><p className="text-slate-400">{key}</p><p className="font-bold capitalize">{value}</p></div>)}
                </div>
                <p className="text-sm text-slate-500">Al confirmar, el backend vuelve a calcular el importe. No se acepta un precio enviado por el navegador como fuente de verdad.</p>
              </div>

              <div className="rounded-2xl bg-[#081126] p-5 text-white">
                <p className="text-xs font-bold uppercase tracking-wider text-cyan-300">Costo estimado del envío</p>
                {quoteLoading ? <div className="mt-5 h-24 animate-pulse rounded-xl bg-white/10" /> : quote ? (
                  <>
                    <p className="mt-2 text-4xl font-black">{currency(quote.total_pen)}</p>
                    <div className="mt-4 space-y-2 border-t border-white/10 pt-4 text-sm text-slate-300">
                      <div className="flex justify-between"><span>Cargo base</span><b>{currency(quote.base_price_pen)}</b></div>
                      <div className="flex justify-between"><span>Peso facturable ({quote.billable_weight_kg} kg)</span><b>{currency(quote.weight_charge_pen)}</b></div>
                      <div className="flex justify-between"><span>Ruta ({quote.estimated_distance_km} km)</span><b>{currency(quote.distance_charge_pen)}</b></div>
                      {quote.special_handling_pen > 0 && <div className="flex justify-between"><span>{quote.special_handling_reason}</span><b>{currency(quote.special_handling_pen)}</b></div>}
                      {quote.priority_surcharge_pen > 0 && <div className="flex justify-between text-orange-200"><span>Recargo urgente</span><b>{currency(quote.priority_surcharge_pen)}</b></div>}
                    </div>
                    <p className="mt-4 text-xs leading-5 text-slate-400">{quote.disclaimer}</p>
                  </>
                ) : <button onClick={loadQuote} className="mt-4 rounded-xl bg-cyan-400 px-4 py-2 text-sm font-black text-slate-950">Calcular costo</button>}
              </div>
            </div>
          )}

          <div className="mt-7 flex items-center justify-between border-t border-slate-100 pt-5">
            <button disabled={step === 1} onClick={() => setStep((current) => current - 1)} className="btn-secondary disabled:opacity-30">Atrás</button>
            {step < 5 ? <button onClick={next} className="btn-primary">Continuar <Icons.arrow className="h-4 w-4" /></button> : <button disabled={loading || quoteLoading || !quote} onClick={submit} className="btn-cyan">{loading ? 'Registrando...' : 'Confirmar y registrar envío'}</button>}
          </div>
        </SectionCard>
      </div>
    </DashboardShell>
  )
}
