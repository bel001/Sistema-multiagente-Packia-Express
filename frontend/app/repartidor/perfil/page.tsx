'use client'
import { useEffect,useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import { getUser,User } from '@/lib/api'
export default function Page(){const[user,setUser]=useState<User|null>(null);useEffect(()=>setUser(getUser()),[]);return <DashboardShell title="Mi perfil" subtitle="Información del usuario operativo de reparto."><div className="mx-auto max-w-2xl"><SectionCard title="Datos del repartidor"><div className="grid gap-4 sm:grid-cols-2">{[['Nombre',user?.name],['Correo',user?.email],['Teléfono',user?.phone||'No registrado'],['Rol','Repartidor']].map(([k,v])=><div key={k} className="rounded-xl bg-slate-50 p-4"><p className="text-xs font-bold uppercase text-slate-400">{k}</p><p className="mt-1 font-black">{v||'—'}</p></div>)}</div></SectionCard></div></DashboardShell>}
