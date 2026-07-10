'use client'
import { useEffect,useMemo,useState } from 'react'
import Link from 'next/link'
import DashboardShell from '@/components/DashboardShell'
import MetricCard from '@/components/MetricCard'
import SectionCard from '@/components/SectionCard'
import PackageTable from '@/components/PackageTable'
import EmptyState from '@/components/EmptyState'
import WorkflowProgress from '@/components/WorkflowProgress'
import StatusBadge from '@/components/StatusBadge'
import { Icons } from '@/components/icons'
import { api,Notification,Package,formatDate } from '@/lib/api'

export default function Page(){
 const[packages,setPackages]=useState<Package[]>([]);const[notifications,setNotifications]=useState<Notification[]>([]);const[loading,setLoading]=useState(true)
 useEffect(()=>{Promise.all([api('/packages/my'),api('/notifications')]).then(([p,n])=>{setPackages(p);setNotifications(n)}).finally(()=>setLoading(false))},[])
 const inRoute=packages.filter(p=>p.status==='En ruta').length,delivered=packages.filter(p=>p.status==='Entregado').length,review=packages.filter(p=>p.requires_review||p.status==='Requiere revisión').length,pendingPayments=packages.filter(p=>p.payment_status==='Pendiente de pago').length
 const active=useMemo(()=>packages.find(p=>!['Entregado','Cancelado'].includes(p.status))||packages[0],[packages])
 return <DashboardShell title="Centro de envíos" subtitle="Gestiona solicitudes, consulta trazabilidad y recibe alertas operativas sin mezclar tareas internas de almacén." actions={<Link href="/cliente/crear-envio" className="btn-cyan"><Icons.plusBox className="h-4 w-4"/>Crear nuevo envío</Link>}>
  <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5"><MetricCard label="Total de envíos" value={packages.length} detail="Todas tus solicitudes" icon={Icons.package} tone="blue"/><MetricCard label="En distribución" value={inRoute} detail="Actualmente en ruta" icon={Icons.truck} tone="amber"/><MetricCard label="Entregados" value={delivered} detail="Recepción confirmada" icon={Icons.check} tone="green"/><MetricCard label="Revisión requerida" value={review} detail="Casos con intervención" icon={Icons.shield} tone="amber"/><MetricCard label="Pagos pendientes" value={pendingPayments} detail="Tarifas finales por pagar" icon={Icons.calculator} tone="cyan"/></div>
  <div className="mt-6 grid gap-6 xl:grid-cols-[1.35fr_.65fr]">
   <SectionCard title="Envío activo" description="El avance se actualiza con cada hito real del proceso">{loading?<div className="h-64 animate-pulse rounded-2xl bg-slate-100"/>:active?<div><div className="flex flex-col gap-4 rounded-2xl bg-[#081126] p-5 text-white sm:flex-row sm:items-center sm:justify-between"><div><p className="text-xs font-bold uppercase tracking-[.18em] text-cyan-300">Seguimiento prioritario</p><h2 className="mt-2 text-2xl font-black">{active.code}</h2><p className="mt-1 text-sm text-slate-300">{active.origin_city} → {active.destination_city}</p></div><div className="flex items-center gap-3"><StatusBadge status={active.status}/><Link href={`/cliente/paquetes/${active.id}`} className="rounded-xl bg-white px-4 py-2 text-sm font-black text-[#081126]">Ver detalle</Link></div></div><div className="mt-5"><WorkflowProgress status={active.status}/></div>{active.review_reason&&<div className="mt-4 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"><b>Intervención requerida:</b> {active.review_reason}</div>}</div>:<EmptyState title="Aún no tienes envíos" description="Crea tu primera solicitud para comenzar."/>}</SectionCard>
   <div className="space-y-6"><SectionCard title="Acciones frecuentes"><div className="grid gap-3"><Link href="/cliente/crear-envio" className="btn-primary justify-start"><Icons.plusBox className="h-4 w-4"/>Registrar un envío</Link><Link href="/cliente/cotizar" className="btn-secondary justify-start"><Icons.calculator className="h-4 w-4"/>Cotizar antes de enviar</Link><Link href="/cliente/rastrear" className="btn-secondary justify-start"><Icons.search className="h-4 w-4"/>Rastrear por código</Link><Link href="/cliente/reclamos" className="btn-secondary justify-start"><Icons.ticket className="h-4 w-4"/>Abrir soporte</Link></div></SectionCard><SectionCard title="Últimas alertas" description={`${notifications.filter(n=>!n.read).length} sin leer`}>{notifications.length?<div className="space-y-3">{notifications.slice(0,4).map(n=><div key={n.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3"><div className="flex gap-3"><span className={`mt-1.5 h-2 w-2 rounded-full ${n.read?'bg-slate-300':'bg-cyan-500'}`}/><div><p className="text-sm text-slate-700">{n.message}</p><p className="mt-1 text-xs text-slate-400">{formatDate(n.created_at)}</p></div></div></div>)}</div>:<EmptyState title="Sin notificaciones"/>}</SectionCard></div>
  </div>
  <div className="mt-6"><SectionCard title="Mis últimos envíos" description="Accede al detalle, timeline y soporte de cada paquete" actions={<Link href="/cliente/mis-paquetes" className="text-sm font-bold text-sky-700">Ver todos →</Link>}>{loading?<div className="h-48 animate-pulse rounded-xl bg-slate-100"/>:<PackageTable packages={packages.slice(0,6)} detailBase="/cliente/paquetes"/>}</SectionCard></div>
 </DashboardShell>
}
