'use client'
import Link from 'next/link'
import StatusBadge from './StatusBadge'
import EmptyState from './EmptyState'
import { Package } from '@/lib/api'

export type QueueAction={label:string;href?:string;onClick?:()=>void;tone?:'primary'|'cyan'|'secondary'}
export default function ActionQueue({rows,title='Cola de trabajo',getAction}:{rows:Package[];title?:string;getAction:(p:Package)=>QueueAction}){
 if(!rows.length)return <EmptyState title={`Sin elementos en ${title.toLowerCase()}`} description="No hay acciones pendientes para este rol."/>
 return <div className="space-y-3">{rows.map(p=>{const a=getAction(p);const cls=a.tone==='cyan'?'btn-cyan':a.tone==='secondary'?'btn-secondary':'btn-primary';return <div key={p.id} className="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between"><div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><p className="font-black text-sky-700">{p.code}</p><StatusBadge status={p.status}/>{p.priority==='urgente'&&<span className="rounded-full bg-orange-50 px-2.5 py-1 text-xs font-bold text-orange-700">Urgente</span>}</div><p className="mt-2 text-sm font-semibold text-slate-700">{p.origin_city} → {p.destination_city}</p><p className="mt-1 text-xs text-slate-400">{p.recipient_name||'Destinatario'} · {p.classification||'Clasificación pendiente'}</p></div>{a.href?<Link href={a.href} className={cls}>{a.label}</Link>:<button onClick={a.onClick} className={cls}>{a.label}</button>}</div>})}</div>
}
