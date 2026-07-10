'use client'
import { useEffect,useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import PackageTable from '@/components/PackageTable'
import { api,Package } from '@/lib/api'
export default function Page(){const[rows,setRows]=useState<Package[]>([]);useEffect(()=>{api('/packages/my').then((p:Package[])=>setRows(p.filter(x=>['Entregado','No entregado'].includes(x.status))))},[]);return <DashboardShell title="Historial de entregas" subtitle="Resultados cerrados vinculados a tu usuario."><SectionCard title={`${rows.length} entregas finalizadas`}><PackageTable packages={rows} detailBase="/paquetes"/></SectionCard></DashboardShell>}
