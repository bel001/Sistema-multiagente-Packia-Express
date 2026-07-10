'use client'
import { useEffect,useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import PackageTable from '@/components/PackageTable'
import StatusBadge from '@/components/StatusBadge'
import { Icons } from '@/components/icons'
import { api,Package } from '@/lib/api'

const stageLabels:Record<string,string>={validacion:'Validación de datos',atencion:'Confirmación al cliente',cubicaje:'Cubicaje y peso volumétrico',clasificacion:'Clasificación',cumplimiento:'Cumplimiento',riesgo:'Riesgo HITL',rutas:'Optimización de ruta',tarificacion:'Tarificación y pago',pago:'Espera de pago',asignacion_repartidor:'Asignación de repartidor',preparacion_despacho:'Preparación de despacho',notificaciones:'Notificación',auditoria:'Auditoría'}

export default function Page(){
 const[packages,setPackages]=useState<Package[]>([]);const[processing,setProcessing]=useState<number|null>(null);const[result,setResult]=useState<any>(null)
 async function load(){setPackages((await api('/packages/my')).filter((p:Package)=>p.status==='Validado'))}
 useEffect(()=>{load()},[])
 async function run(p:Package){setProcessing(p.id);setResult(null);try{const r=await api(`/automation/packages/${p.id}/run`,{method:'POST'});setResult(r);load()}catch(e:any){setResult({error:e.message})}finally{setProcessing(null)}}
 return <DashboardShell title="Procesamiento automático de paquetes" subtitle="El sistema valida, clasifica, calcula ruta y tarifa. Si falta el pago, guarda la corrida y espera al cliente antes de continuar al despacho.">
  <div className="grid gap-6 xl:grid-cols-[1.05fr_.95fr]">
   <SectionCard title={`${packages.length} paquetes validados`} description="La recepción y las mediciones son requisitos previos"><PackageTable packages={packages} detailBase="/paquetes" compact action={p=><button disabled={processing===p.id} onClick={()=>run(p)} className="btn-primary">{processing===p.id?'Ejecutando flujo...':'Procesar automáticamente'}</button>}/></SectionCard>
   <SectionCard title="Evidencia de ejecución" description="Resultado persistido por etapa, incluido el cálculo de tarifa y el estado de pago">{result?<>{result.error?<div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-700">{result.error}</div>:<div><div className={`rounded-2xl border p-5 ${result.requires_review?'border-amber-200 bg-amber-50':'border-emerald-200 bg-emerald-50'}`}><div className="flex items-center justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-wider text-slate-500">Corrida #{result.run_id}</p><h3 className="mt-1 text-xl font-black">{result.code}</h3></div><StatusBadge status={result.status}/></div><p className="mt-3 text-sm text-slate-600">Etapa final: <b>{stageLabels[result.current_stage]||result.current_stage}</b></p>{result.review_reason&&<p className="mt-3 rounded-xl bg-white/70 p-3 text-sm text-amber-900">{result.review_reason}</p>}</div><div className="mt-4 max-h-[560px] space-y-2 overflow-y-auto pr-1">{result.results?.map((r:any,i:number)=><div key={i} className="rounded-2xl border border-slate-100 bg-white p-4"><div className="flex items-start gap-3"><span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#081126] text-xs font-black text-cyan-300">{i+1}</span><div className="min-w-0 flex-1"><p className="text-sm font-black">{r.agent}</p><p className="mt-1 break-words text-xs leading-5 text-slate-500">{Object.entries(r.result||{}).slice(0,4).map(([k,v])=>`${k}: ${Array.isArray(v)?v.join(', '):String(v)}`).join(' · ')}</p></div><Icons.check className="h-5 w-5 text-emerald-500"/></div></div>)}</div></div>}</>:<div className="grid min-h-[500px] place-items-center text-center"><div><div className="mx-auto grid h-16 w-16 place-items-center rounded-2xl bg-violet-50 text-violet-700"><Icons.workflow className="h-8 w-8"/></div><p className="mt-4 font-black">Selecciona un paquete validado</p><p className="mt-1 max-w-sm text-sm text-slate-500">La ejecución mostrará validación, clasificación, riesgo, ruta, costo final y si el flujo debe esperar pago o revisión humana.</p></div></div>}</SectionCard>
  </div>
 </DashboardShell>
}
