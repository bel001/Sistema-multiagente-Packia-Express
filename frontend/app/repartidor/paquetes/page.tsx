'use client'
import { useEffect,useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import PackageTable from '@/components/PackageTable'
import { api,Package } from '@/lib/api'
export default function Page(){const[rows,setRows]=useState<Package[]>([]);useEffect(()=>{api('/packages/my').then(setRows)},[]);return <DashboardShell title="Paquetes asignados" subtitle="Todos los envíos vinculados a tu usuario de reparto."><SectionCard title={`${rows.length} paquetes`} description="Consulta el detalle antes de realizar cualquier actualización."><PackageTable packages={rows} detailBase="/paquetes" action={p=><a href={`/repartidor/entrega/${p.id}`} className="btn-secondary">Abrir</a>}/></SectionCard></DashboardShell>}
