'use client'

import { useEffect, useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import MetricCard from '@/components/MetricCard'
import SectionCard from '@/components/SectionCard'
import { Icons } from '@/components/icons'
import { api } from '@/lib/api'

export default function Page() {
  const [data, setData] = useState<any>({ recommendations: [], llm_gateway: { providers: [] } })
  useEffect(() => { api('/admin/security').then(setData) }, [])

  const controls = [
    ['Control de acceso por rol', data.rbac],
    ['Autenticación JWT', data.jwt],
    ['Hash de contraseñas', data.password_hashing],
    ['Tracking público limitado', data.public_tracking_limited],
    ['Rate limit del chatbot', data.chat_rate_limit],
    ['Guard contra prompt injection', data.prompt_injection_guard],
  ]
  const providers = data.llm_gateway?.providers || []

  return (
    <DashboardShell title="Seguridad e IA" subtitle="Controles, proveedores de lenguaje y mecanismos de respaldo del chatbot.">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Controles activos" value={controls.filter((item) => item[1]).length} icon={Icons.shield} tone="green" />
        <MetricCard label="Intentos bloqueados" value={data.blocked_injection_messages || 0} icon={Icons.warning} tone="amber" />
        <MetricCard label="Llamadas IA" value={data.llm_calls || 0} icon={Icons.chat} tone="blue" />
        <MetricCard label="Fallbacks exitosos" value={data.llm_successful_fallbacks || 0} icon={Icons.workflow} tone="cyan" />
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-2">
        <SectionCard title="Controles implementados">
          <div className="space-y-3">
            {controls.map(([name, enabled]: any) => (
              <div key={name} className="flex items-center justify-between rounded-xl border border-slate-100 p-4">
                <span className="font-bold">{name}</span>
                <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${enabled ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-700'}`}>
                  {enabled ? 'Activo' : 'Pendiente'}
                </span>
              </div>
            ))}
          </div>
        </SectionCard>

        <SectionCard title="Cadena de proveedores del chatbot">
          <div className="mb-4 rounded-xl bg-slate-50 p-4 text-sm text-slate-600">
            Modo actual: <strong>{data.llm_gateway?.mode || 'rules'}</strong>. Respaldo final: <strong>{data.llm_gateway?.final_fallback || 'rules'}</strong>.
          </div>
          <div className="space-y-3">
            {providers.length === 0 && (
              <div className="rounded-xl border border-dashed border-slate-300 p-5 text-sm text-slate-500">
                No hay una API externa configurada. El chatbot opera con reglas y herramientas internas sin costo.
              </div>
            )}
            {providers.map((provider: any) => (
              <div key={`${provider.slot}-${provider.name}`} className="rounded-xl border border-slate-100 p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="font-black text-slate-900">{provider.slot === 'primary' ? 'Proveedor principal' : 'Proveedor secundario'} · {provider.name}</p>
                    <p className="mt-1 text-xs text-slate-500">{provider.style} · {provider.model || 'modelo no definido'}</p>
                  </div>
                  <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${provider.circuit_open ? 'bg-red-50 text-red-700' : 'bg-emerald-50 text-emerald-700'}`}>
                    {provider.circuit_open ? 'Circuito abierto' : 'Disponible para intentar'}
                  </span>
                </div>
                <p className="mt-3 text-xs text-slate-500">Fallos consecutivos: {provider.consecutive_failures || 0}</p>
              </div>
            ))}
          </div>
        </SectionCard>

        <SectionCard title="Salud de llamadas externas">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl bg-slate-50 p-4"><p className="text-xs font-bold text-slate-500">Total</p><p className="mt-1 text-2xl font-black">{data.llm_calls || 0}</p></div>
            <div className="rounded-xl bg-red-50 p-4"><p className="text-xs font-bold text-red-600">Fallidas</p><p className="mt-1 text-2xl font-black text-red-800">{data.llm_failed_calls || 0}</p></div>
            <div className="rounded-xl bg-emerald-50 p-4"><p className="text-xs font-bold text-emerald-600">Fallbacks</p><p className="mt-1 text-2xl font-black text-emerald-800">{data.llm_successful_fallbacks || 0}</p></div>
          </div>
          <p className="mt-4 text-sm text-slate-600">Aunque ambos proveedores fallen, el sistema conserva tracking, cotización, reclamos y consultas básicas mediante el motor gratuito de reglas.</p>
        </SectionCard>

        <SectionCard title="Recomendaciones de producción">
          <div className="space-y-3">
            {data.recommendations?.map((recommendation: string, index: number) => (
              <div key={recommendation} className="flex gap-3 rounded-xl bg-slate-50 p-4">
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-[#081126] text-xs font-black text-cyan-300">{index + 1}</span>
                <p className="text-sm text-slate-700">{recommendation}</p>
              </div>
            ))}
          </div>
        </SectionCard>
      </div>
    </DashboardShell>
  )
}
