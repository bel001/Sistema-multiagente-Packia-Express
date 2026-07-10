'use client'

import { useMemo, useState } from 'react'
import { AutomationRun, formatDate } from '@/lib/api'
import { Icons } from './icons'

const LABELS: Record<string,string> = {
  valid: 'Datos válidos', missing_fields: 'Campos faltantes', message: 'Mensaje generado',
  volume_cm3: 'Volumen', volumetric_weight_kg: 'Peso volumétrico', billable_weight_kg: 'Peso facturable',
  classification: 'Clasificación', dispatch_channel: 'Canal de despacho', allowed: 'Contenido permitido',
  reason: 'Motivo', risk_level: 'Nivel de riesgo', requires_review: 'Requiere revisión',
  distance_km: 'Distancia', estimated_time: 'Tiempo estimado', source: 'Fuente de ruta', source_type: 'Tipo de fuente',
  assigned_driver_id: 'ID de repartidor', driver: 'Repartidor', active_workload: 'Carga activa',
  ready: 'Listo para despacho', route_source: 'Fuente de ruta', sent: 'Notificación enviada', status: 'Estado',
  history_count: 'Eventos de historial', automation_log_count: 'Logs registrados', traceability: 'Trazabilidad',
  business_status: 'Estado del negocio', quoted_price_pen: 'Cotización preliminar', final_price_pen: 'Tarifa final', difference_pen: 'Diferencia', payment_status: 'Estado de pago', waiting_for_customer_payment: 'Espera pago del cliente', base_fee_pen: 'Cargo base', weight_charge_pen: 'Cargo por peso', distance_charge_pen: 'Cargo por distancia', special_handling_pen: 'Manejo especial', priority_surcharge_pen: 'Recargo urgente', subtotal_pen: 'Subtotal', total_pen: 'Total', code: 'Código', priority: 'Prioridad', content_type: 'Tipo de contenido',
  origin_city: 'Origen', destination_city: 'Destino', weight: 'Peso', length: 'Largo', width: 'Ancho', height: 'Alto',
  automation_run_id: 'ID de corrida', error: 'Error', stage: 'Etapa', package_id: 'Paquete',
}

const AGENT_META: Record<string,{description:string;tone:string;short:string}> = {
  'Agente Validador de Datos': {short:'Validación',description:'Comprueba que el paquete tenga los datos mínimos y mediciones consistentes.',tone:'blue'},
  'Agente Atención al Cliente': {short:'Atención',description:'Genera la confirmación operativa inicial y deja evidencia en el historial.',tone:'cyan'},
  'Agente de Cubicaje y Peso Volumétrico': {short:'Cubicaje',description:'Calcula volumen, peso volumétrico y peso facturable.',tone:'purple'},
  'Agente Clasificador': {short:'Clasificación',description:'Asigna tamaño y canal según volumen, prioridad y reglas configuradas.',tone:'violet'},
  'Agente de Cumplimiento y Restricciones': {short:'Cumplimiento',description:'Evalúa restricciones del contenido y detiene envíos no conformes.',tone:'amber'},
  'Agente Evaluador de Riesgo': {short:'Riesgo',description:'Decide si el flujo continúa o necesita revisión humana.',tone:'orange'},
  'Agente Optimizador de Rutas': {short:'Rutas',description:'Calcula distancia y tiempo con OSRM; utiliza Haversine como contingencia.',tone:'indigo'},
  'Agente de Tarificación': {short:'Costo y pago',description:'Calcula la tarifa final con peso facturable, distancia, prioridad y manejo especial; pausa el flujo si falta el pago.',tone:'emerald'},
  'Agente Asignador de Repartidor': {short:'Asignación',description:'Selecciona un repartidor disponible considerando su carga activa.',tone:'sky'},
  'Agente Preparador de Despacho': {short:'Despacho',description:'Verifica que el envío esté listo para que el repartidor inicie la ruta.',tone:'teal'},
  'Agente de Notificaciones': {short:'Notificación',description:'Informa al cliente y registra el mensaje enviado.',tone:'emerald'},
  'Agente Auditor de Trazabilidad': {short:'Auditoría',description:'Comprueba que historial, logs y estado final sean coherentes.',tone:'slate'},
  'Orquestador LangGraph': {short:'Orquestador',description:'Coordina nodos, decisiones condicionales y recuperación ante fallos.',tone:'red'},
}

const toneClasses:Record<string,string>={
  blue:'bg-blue-50 text-blue-700 ring-blue-100',cyan:'bg-cyan-50 text-cyan-700 ring-cyan-100',purple:'bg-purple-50 text-purple-700 ring-purple-100',
  violet:'bg-violet-50 text-violet-700 ring-violet-100',amber:'bg-amber-50 text-amber-700 ring-amber-100',orange:'bg-orange-50 text-orange-700 ring-orange-100',
  indigo:'bg-indigo-50 text-indigo-700 ring-indigo-100',sky:'bg-sky-50 text-sky-700 ring-sky-100',teal:'bg-teal-50 text-teal-700 ring-teal-100',
  emerald:'bg-emerald-50 text-emerald-700 ring-emerald-100',slate:'bg-slate-100 text-slate-700 ring-slate-200',red:'bg-red-50 text-red-700 ring-red-100'
}

function humanize(key:string){return LABELS[key]||key.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase())}
function renderValue(key:string,value:any){
  if(value===null||value===undefined||value==='') return '—'
  if(typeof value==='boolean') return value?'Sí':'No'
  if(key==='distance_km') return `${value} km`
  if(['weight','volumetric_weight_kg','billable_weight_kg'].includes(key)) return `${value} kg`
  if(['volume_cm3'].includes(key)) return `${Number(value).toLocaleString('es-PE')} cm³`
  if(key.endsWith('_pen')||['quoted_price_pen','final_price_pen'].includes(key)) return new Intl.NumberFormat('es-PE',{style:'currency',currency:'PEN'}).format(Number(value)||0)
  if(typeof value==='object') return JSON.stringify(value)
  return String(value)
}
function agentStatus(result:any){
  if(result?.error) return {label:'Error',className:'bg-red-50 text-red-700',icon:Icons.x}
  if(result?.waiting_for_customer_payment||result?.payment_status==='Pendiente de pago'||result?.status==='waiting') return {label:'Espera pago',className:'bg-cyan-50 text-cyan-700',icon:Icons.clock}
  if(result?.requires_review||result?.risk_level==='alto'||result?.status==='review') return {label:'Revisión',className:'bg-amber-50 text-amber-700',icon:Icons.warning}
  return {label:'Completado',className:'bg-emerald-50 text-emerald-700',icon:Icons.check}
}

function KeyValueGrid({value}:{value:any}){
  if(!value||typeof value!=='object') return <p className="text-sm text-slate-500">Sin datos estructurados.</p>
  const entries=Object.entries(value).filter(([k])=>k!=='automation_run_id')
  return <div className="grid gap-3 sm:grid-cols-2">{entries.map(([key,val])=><div key={key} className="rounded-2xl border border-slate-200 bg-white p-4">
    <p className="text-[11px] font-black uppercase tracking-wide text-slate-400">{humanize(key)}</p>
    <p className="mt-1 break-words text-sm font-bold text-slate-800">{renderValue(key,val)}</p>
  </div>)}</div>
}

function AgentStep({item,index,total}:{item:any;index:number;total:number}){
  const [open,setOpen]=useState(index===total-1)
  const meta=AGENT_META[item.agent]||{short:item.agent,description:'Nodo especializado del flujo de automatización.',tone:'slate'}
  const status=agentStatus(item.result)
  const StatusIcon=status.icon
  const highlights=Object.entries(item.result||{}).filter(([key,val])=>key!=='automation_run_id'&&val!==null&&val!==undefined).slice(0,4)
  return <article className="relative pl-12">
    {index<total-1&&<span className="absolute left-[19px] top-10 h-[calc(100%+8px)] w-px bg-slate-200"/>}
    <div className={`absolute left-0 top-1 grid h-10 w-10 place-items-center rounded-2xl ring-4 ring-white ${toneClasses[meta.tone]||toneClasses.slate}`}>
      <span className="text-xs font-black">{String(index+1).padStart(2,'0')}</span>
    </div>
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:border-slate-300 hover:shadow-md">
      <button onClick={()=>setOpen(v=>!v)} className="flex w-full items-start justify-between gap-4 p-5 text-left">
        <div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><h4 className="font-black text-slate-900">{meta.short}</h4><span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[10px] font-black ${status.className}`}><StatusIcon className="h-3 w-3"/>{status.label}</span></div><p className="mt-1 text-sm leading-relaxed text-slate-500">{meta.description}</p>
          {!!highlights.length&&<div className="mt-3 flex flex-wrap gap-2">{highlights.map(([key,val])=><span key={key} className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-600"><b>{humanize(key)}:</b> {renderValue(key,val)}</span>)}</div>}
        </div><span className={`mt-1 text-slate-400 transition ${open?'rotate-90':''}`}><Icons.chevron className="h-5 w-5"/></span>
      </button>
      {open&&<div className="border-t border-slate-100 bg-slate-50/70 p-5"><KeyValueGrid value={item.result}/></div>}
    </div>
  </article>
}

export default function AutomationDetail({selected,onClose}:{selected:any;onClose:()=>void}){
  const [tab,setTab]=useState<'summary'|'technical'>('summary')
  const isLog=Boolean(selected.agent_name)
  const results=useMemo(()=>isLog?[]:(Array.isArray(selected.result_json)?selected.result_json:[]),[selected,isLog])
  const statusClass=selected.status==='completed'||selected.status==='success'?'bg-emerald-50 text-emerald-700':selected.status==='paused'||selected.status==='review'||selected.status==='waiting_payment'?'bg-amber-50 text-amber-700':selected.status==='failed'||selected.status==='error'?'bg-red-50 text-red-700':'bg-blue-50 text-blue-700'
  async function copyJson(){try{await navigator.clipboard.writeText(JSON.stringify(isLog?{input:selected.input_json,output:selected.output_json}:selected.result_json,null,2))}catch{}}
  return <div className="fixed inset-0 z-[70] bg-slate-950/55 backdrop-blur-sm" role="dialog" aria-modal="true" aria-label="Detalle de automatización">
    <div className="absolute inset-y-0 right-0 flex w-full max-w-4xl flex-col bg-slate-50 shadow-2xl">
      <header className="border-b border-slate-200 bg-white px-5 py-5 sm:px-8">
        <div className="flex items-start justify-between gap-4"><div className="min-w-0"><p className="text-[11px] font-black uppercase tracking-[.16em] text-cyan-600">{isLog?'Ejecución de agente':'Corrida de automatización'}</p><div className="mt-1 flex flex-wrap items-center gap-3"><h2 className="truncate text-2xl font-black text-slate-950">{isLog?selected.agent_name:`Corrida #${selected.id}`}</h2><span className={`rounded-full px-3 py-1 text-xs font-black ${statusClass}`}>{selected.status||'sin estado'}</span></div><p className="mt-1 text-sm text-slate-500">Paquete #{selected.package_id} · {isLog?`${selected.duration_ms||0} ms`:selected.thread_id}</p></div><button onClick={onClose} className="grid h-10 w-10 shrink-0 place-items-center rounded-xl border border-slate-200 bg-white text-slate-500 transition hover:bg-slate-100" aria-label="Cerrar"><Icons.x className="h-5 w-5"/></button></div>
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3"><div className="flex rounded-xl border border-slate-200 bg-slate-100 p-1"><button onClick={()=>setTab('summary')} className={`rounded-lg px-4 py-2 text-xs font-black ${tab==='summary'?'bg-white text-slate-900 shadow-sm':'text-slate-500'}`}>Resumen operativo</button><button onClick={()=>setTab('technical')} className={`rounded-lg px-4 py-2 text-xs font-black ${tab==='technical'?'bg-white text-slate-900 shadow-sm':'text-slate-500'}`}>JSON técnico</button></div><button onClick={copyJson} className="btn-secondary px-3 py-2 text-xs">Copiar JSON</button></div>
      </header>
      <main className="flex-1 overflow-y-auto p-5 sm:p-8">
        {tab==='summary'?(isLog?<div className="space-y-6"><section><div className="mb-3 flex items-center gap-2"><span className="grid h-9 w-9 place-items-center rounded-xl bg-blue-50 text-blue-700"><Icons.inbox className="h-4 w-4"/></span><div><h3 className="font-black">Datos de entrada</h3><p className="text-xs text-slate-500">Información que recibió el agente.</p></div></div><KeyValueGrid value={selected.input_json}/></section><section><div className="mb-3 flex items-center gap-2"><span className="grid h-9 w-9 place-items-center rounded-xl bg-emerald-50 text-emerald-700"><Icons.check className="h-4 w-4"/></span><div><h3 className="font-black">Resultado producido</h3><p className="text-xs text-slate-500">Salida persistida para el siguiente nodo.</p></div></div><KeyValueGrid value={selected.output_json}/></section></div>:<div>
          <div className="mb-6 grid gap-3 sm:grid-cols-4"><div className="rounded-2xl border border-slate-200 bg-white p-4"><p className="text-xs font-bold text-slate-400">Estado final</p><p className="mt-1 font-black">{selected.current_stage||'—'}</p></div><div className="rounded-2xl border border-slate-200 bg-white p-4"><p className="text-xs font-bold text-slate-400">Agentes ejecutados</p><p className="mt-1 font-black">{results.length}</p></div><div className="rounded-2xl border border-slate-200 bg-white p-4"><p className="text-xs font-bold text-slate-400">Inicio</p><p className="mt-1 text-sm font-black">{formatDate(selected.started_at)}</p></div><div className="rounded-2xl border border-slate-200 bg-white p-4"><p className="text-xs font-bold text-slate-400">Finalización</p><p className="mt-1 text-sm font-black">{formatDate(selected.completed_at)}</p></div></div>
          {selected.error_message&&<div className="mb-6 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"><b>Error controlado:</b> {selected.error_message}</div>}
          <div className="space-y-4">{results.length?results.map((item:any,index:number)=><AgentStep key={`${item.agent}-${index}`} item={item} index={index} total={results.length}/>):<div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">Esta corrida todavía no tiene resultados persistidos.</div>}</div>
        </div>):<pre className="min-h-full overflow-auto rounded-2xl bg-[#050b1c] p-5 text-xs leading-6 text-cyan-100 shadow-inner">{JSON.stringify(isLog?{input:selected.input_json,output:selected.output_json}:selected.result_json,null,2)}</pre>}
      </main>
    </div>
  </div>
}
