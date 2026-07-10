'use client'
import { useEffect,useMemo,useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import PackageTable from '@/components/PackageTable'
import { Icons } from '@/components/icons'
import { api,Package } from '@/lib/api'
export default function Page(){const[rows,setRows]=useState<Package[]>([]);const[q,setQ]=useState('');const[status,setStatus]=useState('Todos');useEffect(()=>{api('/admin/packages').then(setRows)},[]);const statuses=['Todos',...Array.from(new Set(rows.map(p=>p.status)))];const filtered=useMemo(()=>rows.filter(p=>(status==='Todos'||p.status===status)&&`${p.code} ${p.origin_city} ${p.destination_city} ${p.recipient_name}`.toLowerCase().includes(q.toLowerCase())),[rows,q,status]);return <DashboardShell title="Gestión de paquetes" subtitle="Consulta todos los envíos y accede a su historial operativo."><SectionCard title={`${filtered.length} paquetes`} description="Vista global de la operación" actions={<div className="flex flex-wrap gap-2"><div className="relative"><Icons.search className="absolute left-3 top-3 h-4 w-4 text-slate-400"/><input className="field w-64 pl-9" value={q} onChange={e=>setQ(e.target.value)} placeholder="Código, ciudad o destinatario"/></div><select className="field w-48" value={status} onChange={e=>setStatus(e.target.value)}>{statuses.map(s=><option key={s}>{s}</option>)}</select></div>}><PackageTable packages={filtered} detailBase="/paquetes"/></SectionCard></DashboardShell>}
