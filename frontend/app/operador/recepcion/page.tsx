'use client'
import { useEffect,useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import PackageTable from '@/components/PackageTable'
import { api,Package } from '@/lib/api'
export default function Page(){const[packages,setPackages]=useState<Package[]>([]);const[msg,setMsg]=useState('');async function load(){setPackages((await api('/packages/my')).filter((p:Package)=>p.status==='Registrado'))}useEffect(()=>{load()},[]);async function receive(p:Package){setMsg('');try{await api(`/packages/${p.id}/receive`,{method:'PUT'});setMsg(`${p.code} fue recibido en almacén y quedó listo para validar.`);load()}catch(e:any){setMsg(e.message)}}return <DashboardShell title="Recepción de paquetes" subtitle="Confirma el ingreso físico antes de ejecutar mediciones y agentes."><SectionCard title={`${packages.length} paquetes pendientes`} description="Verifica código, estado físico y coincidencia con la solicitud digital.">{msg&&<div className="mb-4 rounded-xl bg-emerald-50 p-3 text-sm font-bold text-emerald-700">{msg}</div>}<PackageTable packages={packages} detailBase="/paquetes" action={p=><button onClick={()=>receive(p)} className="btn-primary">Confirmar recepción</button>}/></SectionCard></DashboardShell>}
