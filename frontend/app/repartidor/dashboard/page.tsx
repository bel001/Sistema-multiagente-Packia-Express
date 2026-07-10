'use client'
import { useEffect,useMemo,useState } from 'react'
import Link from 'next/link'
import DashboardShell from '@/components/DashboardShell'
import MetricCard from '@/components/MetricCard'
import SectionCard from '@/components/SectionCard'
import ActionQueue from '@/components/ActionQueue'
import { Icons } from '@/components/icons'
import { api,Package } from '@/lib/api'

export default function Page(){
 const[packages,setPackages]=useState<Package[]>([]);useEffect(()=>{api('/packages/my').then(setPackages)},[])
 const queues=useMemo(()=>({ready:packages.filter(p=>['Asignado a repartidor','Listo para despacho'].includes(p.status)),route:packages.filter(p=>p.status==='En ruta'),failed:packages.filter(p=>p.status==='No entregado'),delivered:packages.filter(p=>p.status==='Entregado')}),[packages])
 const priority=[...queues.route,...queues.ready,...queues.failed].sort((a,b)=>(a.priority==='urgente'?-1:1)-(b.priority==='urgente'?-1:1)).slice(0,7)
 return <DashboardShell title="Jornada de reparto" subtitle="La vista del repartidor prioriza iniciar ruta, confirmar visitas, reintentar fallidos y cerrar entregas; no expone funciones de almacén." actions={<Link href="/repartidor/ruta" className="btn-cyan"><Icons.route className="h-4 w-4"/>Abrir ruta del día</Link>}>
  <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"><MetricCard label="Listos para salir" value={queues.ready.length} icon={Icons.package} tone="blue"/><MetricCard label="En ruta" value={queues.route.length} icon={Icons.truck} tone="amber"/><MetricCard label="Entregados" value={queues.delivered.length} icon={Icons.check} tone="green"/><MetricCard label="Reintentos" value={queues.failed.length} icon={Icons.warning} tone="red"/></div>
  <div className="mt-6 grid gap-6 xl:grid-cols-[1.3fr_.7fr]"><SectionCard title="Próximas acciones" description="Cada botón respeta el estado y la asignación del paquete"><ActionQueue rows={priority} getAction={p=>p.status==='En ruta'?{label:'Confirmar visita',href:`/repartidor/entrega/${p.id}`,tone:'cyan'}:p.status==='No entregado'?{label:'Gestionar reintento',href:'/repartidor/fallidos',tone:'secondary'}:{label:'Iniciar ruta',href:'/repartidor/ruta'}}/></SectionCard><SectionCard title="Reglas de la jornada" description="Control de negocio aplicado"><div className="space-y-3">{[['1','No saltar estados','Primero inicia ruta; luego registra el resultado.'],['2','Verificar asignación','Solo puedes operar paquetes vinculados a tu cuenta.'],['3','Registrar evidencia','Receptor, motivo y observación quedan auditados.'],['4','Controlar reintentos','Al alcanzar el límite, el paquete vuelve a almacén.']].map(([n,t,d])=><div key={n} className="flex gap-3 rounded-xl bg-slate-50 p-3"><span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#081126] font-black text-cyan-300">{n}</span><div><p className="text-sm font-black">{t}</p><p className="text-xs leading-5 text-slate-500">{d}</p></div></div>)}</div></SectionCard></div>
 </DashboardShell>
}
