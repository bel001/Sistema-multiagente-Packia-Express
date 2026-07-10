'use client'
import { useEffect,useMemo,useState } from 'react'
import Link from 'next/link'
import DashboardShell from '@/components/DashboardShell'
import MetricCard from '@/components/MetricCard'
import SectionCard from '@/components/SectionCard'
import ActionQueue from '@/components/ActionQueue'
import { Icons } from '@/components/icons'
import { api,Package,Ticket,HumanReview } from '@/lib/api'

export default function Page(){
 const[packages,setPackages]=useState<Package[]>([]);const[logs,setLogs]=useState<any[]>([]);const[tickets,setTickets]=useState<Ticket[]>([]);const[reviews,setReviews]=useState<HumanReview[]>([])
 useEffect(()=>{Promise.all([api('/packages/my'),api('/automation/logs'),api('/tickets/operational'),api('/automation/reviews')]).then(([p,l,t,r])=>{setPackages(p);setLogs(l);setTickets(t);setReviews(r)})},[])
 const queues=useMemo(()=>({registered:packages.filter(p=>p.status==='Registrado'),received:packages.filter(p=>p.status==='Recibido en almacén'),validated:packages.filter(p=>p.status==='Validado'),review:packages.filter(p=>p.status==='Requiere revisión'),returns:packages.filter(p=>p.status==='No entregado'),dispatch:packages.filter(p=>['Ruta asignada','Asignado a repartidor','Listo para despacho'].includes(p.status))}),[packages])
 const priority=[...queues.registered,...queues.received,...queues.validated,...queues.review,...queues.returns].slice(0,8)
 const avg=logs.length?Math.round(logs.reduce((s,l)=>s+(l.duration_ms||0),0)/logs.length):0
 return <DashboardShell title="Centro operativo de almacén" subtitle="Cada cola corresponde a una responsabilidad real: recibir, validar, automatizar, resolver excepciones y preparar despacho.">
  <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-6"><MetricCard label="Por recibir" value={queues.registered.length} icon={Icons.inbox} tone="blue"/><MetricCard label="Por validar" value={queues.received.length} icon={Icons.scan} tone="cyan"/><MetricCard label="Listos para agentes" value={queues.validated.length} icon={Icons.workflow} tone="purple"/><MetricCard label="Revisión humana" value={reviews.length} icon={Icons.shield} tone="amber"/><MetricCard label="Incidencias / retornos" value={tickets.filter(t=>['Abierto','En revisión'].includes(t.status)).length+queues.returns.length} icon={Icons.warning} tone="red"/><MetricCard label="Tiempo por agente" value={`${avg} ms`} icon={Icons.clock} tone="green"/></div>
  <div className="mt-6 grid gap-6 xl:grid-cols-[1.35fr_.65fr]">
   <SectionCard title="Cola prioritaria" description="El sistema dirige al operador a la siguiente acción válida"><ActionQueue rows={priority} getAction={p=>p.status==='Registrado'?{label:'Recepcionar',href:'/operador/recepcion'}:p.status==='Recibido en almacén'?{label:'Validar medidas',href:'/operador/validacion',tone:'cyan'}:p.status==='Validado'?{label:'Ejecutar agentes',href:'/operador/clasificacion'}:p.status==='No entregado'?{label:'Gestionar retorno',href:'/operador/incidencias',tone:'secondary'}:{label:'Resolver revisión',href:'/operador/revision',tone:'secondary'}}/></SectionCard>
   <div className="space-y-6"><SectionCard title="Flujo operativo obligatorio" description="No se permiten saltos de estado"><div className="space-y-3">{[['1','Recepción física','Confirma que el paquete ingresó al almacén'],['2','Validación','Verifica peso, dimensiones y contenido'],['3','Automatización','Clasifica, controla, optimiza ruta y asigna'],['4','Excepciones','Resuelve HITL o solicita corrección'],['5','Despacho','El repartidor inicia la distribución']].map(([n,t,d])=><div key={n} className="flex gap-3 rounded-xl border border-slate-100 bg-slate-50 p-3"><span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#081126] font-black text-cyan-300">{n}</span><div><p className="text-sm font-black">{t}</p><p className="text-xs leading-5 text-slate-500">{d}</p></div></div>)}</div></SectionCard><SectionCard title="Acciones rápidas"><div className="grid gap-2"><Link href="/operador/recepcion" className="btn-primary justify-start"><Icons.inbox className="h-4 w-4"/>Recepción</Link><Link href="/operador/validacion" className="btn-secondary justify-start"><Icons.scan className="h-4 w-4"/>Validación física</Link><Link href="/operador/clasificacion" className="btn-cyan justify-start"><Icons.workflow className="h-4 w-4"/>Automatización</Link><Link href="/operador/revision" className="btn-secondary justify-start"><Icons.shield className="h-4 w-4"/>Revisión humana</Link></div></SectionCard></div>
  </div>
 </DashboardShell>
}
