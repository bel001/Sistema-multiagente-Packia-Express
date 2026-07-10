'use client'
import { useEffect,useMemo,useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import MetricCard from '@/components/MetricCard'
import StatusBadge from '@/components/StatusBadge'
import EmptyState from '@/components/EmptyState'
import { Icons } from '@/components/icons'
import { api,HumanReview } from '@/lib/api'

export default function Page(){
 const[rows,setRows]=useState<HumanReview[]>([]);const[notes,setNotes]=useState<Record<number,string>>({});const[msg,setMsg]=useState('');const[stage,setStage]=useState('Todos')
 async function load(){setRows(await api('/automation/reviews'))}
 useEffect(()=>{load()},[])
 const stages=['Todos',...Array.from(new Set(rows.map(r=>r.stage)))]
 const filtered=useMemo(()=>rows.filter(r=>stage==='Todos'||r.stage===stage),[rows,stage])
 async function decide(r:HumanReview,decision:'aprobar'|'rechazar'|'solicitar_correccion'){
  const note=notes[r.id]?.trim();if(!note){setMsg('La decisión necesita una justificación.');return}
  try{const res=await api(`/automation/reviews/${r.id}/decision`,{method:'POST',body:JSON.stringify({decision,note})});setMsg(`${r.package?.code||r.package_id}: ${decision}. Nuevo estado: ${res.status}.`);load()}catch(e:any){setMsg(e.message)}
 }
 return <DashboardShell title="Gobierno de revisiones humanas" subtitle="Supervisa excepciones, riesgo, cumplimiento y capacidad operativa con evidencia de cada decisión." actions={<select className="field w-56" value={stage} onChange={e=>setStage(e.target.value)}>{stages.map(s=><option key={s}>{s}</option>)}</select>}>
  <div className="grid gap-4 sm:grid-cols-3"><MetricCard label="Pendientes" value={rows.length} icon={Icons.shield} tone="amber"/><MetricCard label="Bloqueantes" value={rows.filter(r=>r.risk_level==='bloqueante').length} icon={Icons.warning} tone="red"/><MetricCard label="Corridas pausadas" value={new Set(rows.map(r=>r.automation_run_id).filter(Boolean)).size} icon={Icons.workflow} tone="purple"/></div>
  {msg&&<div className="mt-5 rounded-xl border border-cyan-200 bg-cyan-50 p-3 text-sm font-bold text-cyan-800">{msg}</div>}
  <div className="mt-6">{filtered.length?<div className="grid gap-5 xl:grid-cols-2">{filtered.map(r=>{const p=r.package;return <SectionCard key={r.id} title={`${p?.code||`Paquete #${r.package_id}`} · revisión #${r.id}`} actions={<span className={`rounded-full px-3 py-1 text-xs font-black ${r.risk_level==='bloqueante'?'bg-red-50 text-red-700':'bg-amber-50 text-amber-700'}`}>{r.stage} / {r.risk_level}</span>}>
   <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm leading-6 text-amber-900"><b>Motivo:</b> {r.reason}</div>
   {p&&<div className="mt-4 grid grid-cols-2 gap-3 text-sm">{[['Estado',p.status],['Ruta',`${p.origin_city} → ${p.destination_city}`],['Peso',`${p.weight} kg`],['Volumen',`${p.volume||'—'} cm³`],['Contenido',p.content_type||'—'],['Prioridad',p.priority]].map(([k,v])=><div key={k} className="rounded-xl bg-slate-50 p-3"><p className="text-xs font-bold uppercase text-slate-400">{k}</p><div className="mt-1 font-bold capitalize">{k==='Estado'?<StatusBadge status={String(v)}/>:v}</div></div>)}</div>}
   <textarea className="field mt-4 min-h-24" value={notes[r.id]||''} onChange={e=>setNotes({...notes,[r.id]:e.target.value})} placeholder="Fundamento de la decisión, evidencia revisada y condición de continuidad..."/>
   <div className="mt-4 grid gap-2 sm:grid-cols-3"><button onClick={()=>decide(r,'aprobar')} className="btn-cyan"><Icons.check className="h-4 w-4"/>Aprobar</button><button onClick={()=>decide(r,'solicitar_correccion')} className="btn-secondary"><Icons.scan className="h-4 w-4"/>Corrección</button><button onClick={()=>decide(r,'rechazar')} className="inline-flex items-center justify-center gap-2 rounded-xl bg-red-600 px-4 py-2.5 text-sm font-bold text-white"><Icons.x className="h-4 w-4"/>Retener</button></div>
  </SectionCard>})}</div>:<EmptyState title="Sin revisiones con ese filtro" description="No existen casos esperando decisión."/>}</div>
 </DashboardShell>
}
