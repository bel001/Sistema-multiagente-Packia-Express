'use client'
import { useEffect,useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import StatusBadge from '@/components/StatusBadge'
import EmptyState from '@/components/EmptyState'
import { Icons } from '@/components/icons'
import { api,HumanReview } from '@/lib/api'

export default function Page(){
 const[rows,setRows]=useState<HumanReview[]>([]);const[notes,setNotes]=useState<Record<number,string>>({});const[msg,setMsg]=useState('')
 async function load(){setRows(await api('/automation/reviews'))}
 useEffect(()=>{load()},[])
 async function decide(r:HumanReview,decision:'aprobar'|'rechazar'|'solicitar_correccion'){
  const note=notes[r.id]?.trim();if(!note){setMsg('Escribe una justificación antes de registrar la decisión.');return}
  try{const res=await api(`/automation/reviews/${r.id}/decision`,{method:'POST',body:JSON.stringify({decision,note})});setMsg(`${r.package?.code||r.package_id}: decisión registrada. Estado actual: ${res.status}.`);load()}catch(e:any){setMsg(e.message)}
 }
 return <DashboardShell title="Revisión humana" subtitle="Los agentes pausan el flujo ante riesgo, restricciones, errores o falta de capacidad. Toda decisión queda firmada y trazable.">
  {msg&&<div className="mb-5 rounded-xl border border-cyan-200 bg-cyan-50 p-3 text-sm font-bold text-cyan-800">{msg}</div>}
  {rows.length?<div className="grid gap-5 xl:grid-cols-2">{rows.map(r=>{const p=r.package;return <SectionCard key={r.id} title={`${p?.code||`Paquete #${r.package_id}`} · ${r.stage}`} actions={<span className={`rounded-full px-3 py-1 text-xs font-black ${r.risk_level==='bloqueante'?'bg-red-50 text-red-700':'bg-amber-50 text-amber-700'}`}>{r.risk_level}</span>}>
   <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4"><p className="flex items-center gap-2 font-black text-amber-900"><Icons.warning className="h-5 w-5"/>Motivo detectado</p><p className="mt-2 text-sm leading-6 text-amber-900">{r.reason}</p></div>
   {p&&<div className="mt-4 grid grid-cols-2 gap-3 text-sm">{[['Estado',p.status],['Peso',`${p.weight} kg`],['Contenido',p.content_type||'—'],['Prioridad',p.priority],['Clasificación',p.classification||'Pendiente'],['Ruta',`${p.origin_city} → ${p.destination_city}`]].map(([k,v])=><div key={k} className="rounded-xl bg-slate-50 p-3"><p className="text-xs font-bold uppercase text-slate-400">{k}</p><div className="mt-1 font-bold capitalize">{k==='Estado'?<StatusBadge status={String(v)}/>:v}</div></div>)}</div>}
   <label className="mt-4 block"><span className="label">Justificación obligatoria</span><textarea className="field min-h-24" value={notes[r.id]||''} onChange={e=>setNotes({...notes,[r.id]:e.target.value})} placeholder="Describe la verificación realizada y la razón de la decisión."/></label>
   <div className="mt-4 grid gap-2 sm:grid-cols-3"><button onClick={()=>decide(r,'aprobar')} className="btn-cyan"><Icons.check className="h-4 w-4"/>Aprobar</button><button onClick={()=>decide(r,'solicitar_correccion')} className="btn-secondary"><Icons.scan className="h-4 w-4"/>Solicitar corrección</button><button onClick={()=>decide(r,'rechazar')} className="inline-flex items-center justify-center gap-2 rounded-xl bg-red-600 px-4 py-2.5 text-sm font-bold text-white"><Icons.x className="h-4 w-4"/>Retener</button></div>
  </SectionCard>})}</div>:<EmptyState title="No hay revisiones pendientes" description="Todos los casos críticos fueron resueltos o el flujo continúa automáticamente."/>}
 </DashboardShell>
}
