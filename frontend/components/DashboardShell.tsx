'use client'
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useEffect, useMemo, useState } from 'react'
import { getUser, logout, User } from '@/lib/api'
import { roleNavigation } from '@/lib/navigation'
import { Icons } from './icons'

const roleLabels:Record<string,string>={cliente:'Cliente',operador:'Operador de almacén',repartidor:'Repartidor',admin:'Administrador'}
const roleAlerts:Record<string,string>={cliente:'/cliente/notificaciones',operador:'/operador/incidencias',repartidor:'/repartidor/ruta',admin:'/admin/revision'}

export default function DashboardShell({ title, subtitle, children, actions }:{title:string;subtitle?:string;children:React.ReactNode;actions?:React.ReactNode}){
  const pathname=usePathname(); const router=useRouter();
  const [user,setUser]=useState<User|null>(null); const [mobileOpen,setMobileOpen]=useState(false)
  useEffect(()=>{const u=getUser(); if(!u){router.replace('/login');return} setUser(u); const root=pathname.split('/')[1]; if(root && ['cliente','operador','repartidor','admin'].includes(root) && root!==u.role){router.replace(`/${u.role}/dashboard`)}},[pathname,router])
  const items=useMemo(()=>user?roleNavigation[user.role]||[]:[],[user])
  if(!user) return <div className="min-h-screen grid place-items-center bg-slate-50"><div className="h-10 w-10 animate-spin rounded-full border-4 border-slate-200 border-t-cyan-500"/></div>
  const Sidebar=()=> <aside className="flex h-full flex-col bg-[#081126] text-white">
    <div className="px-6 pt-7 pb-5"><Link href="/" className="text-xl font-black tracking-tight">Pack<span className="text-cyan-400">IA</span> Express</Link><div className="mt-5 rounded-2xl border border-white/10 bg-white/[.06] p-3"><div className="flex items-center gap-3"><div className="grid h-10 w-10 place-items-center rounded-xl bg-cyan-400/15 text-cyan-300 font-black">{user.name.slice(0,1)}</div><div className="min-w-0"><p className="truncate text-sm font-bold">{user.name}</p><p className="text-xs text-slate-400">{roleLabels[user.role]}</p></div></div></div></div>
    <nav className="flex-1 overflow-y-auto px-3 pb-4">
      {items.map((item,index)=>{const prev=items[index-1];const showSection=item.section && item.section!==prev?.section;const active=pathname===item.href || (item.href!==`/${user.role}/dashboard`&&pathname.startsWith(item.href));const Icon=item.icon;return <div key={item.href}>{showSection&&<p className="px-3 pt-5 pb-2 text-[10px] font-bold uppercase tracking-[.18em] text-slate-500">{item.section}</p>}<Link onClick={()=>setMobileOpen(false)} href={item.href} className={`mb-1 flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${active?'bg-cyan-400 text-slate-950 shadow-lg shadow-cyan-500/10':'text-slate-300 hover:bg-white/[.07] hover:text-white'}`}><Icon className="h-5 w-5"/><span>{item.label}</span></Link></div>})}
    </nav>
    <div className="border-t border-white/10 p-4"><Link href="/" className="mb-2 flex items-center gap-3 rounded-xl px-3 py-2 text-sm text-slate-400 hover:bg-white/[.06] hover:text-white"><Icons.home className="h-5 w-5"/>Ir a la web pública</Link><button onClick={logout} className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-sm text-slate-400 hover:bg-red-500/10 hover:text-red-300"><Icons.logout className="h-5 w-5"/>Cerrar sesión</button></div>
  </aside>
  return <div className="min-h-screen bg-[#f5f7fb] text-slate-950">
    <div className="fixed inset-y-0 left-0 z-40 hidden w-[280px] lg:block"><Sidebar/></div>
    {mobileOpen&&<div className="fixed inset-0 z-50 lg:hidden"><button aria-label="Cerrar menú" onClick={()=>setMobileOpen(false)} className="absolute inset-0 bg-slate-950/50 backdrop-blur-sm"/><div className="relative h-full w-[290px]"><Sidebar/></div></div>}
    <div className="lg:pl-[280px]">
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur-xl"><div className="flex h-[72px] items-center justify-between px-4 sm:px-6 lg:px-8"><div className="flex items-center gap-3"><button onClick={()=>setMobileOpen(true)} className="rounded-xl border border-slate-200 p-2.5 lg:hidden"><Icons.menu className="h-5 w-5"/></button><div><p className="text-xs font-medium text-slate-400">PackIA / {roleLabels[user.role]}</p><p className="font-bold text-slate-800 sm:hidden">{title}</p></div></div><div className="flex items-center gap-3"><span className="hidden rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-bold text-emerald-700 sm:inline-flex">● Sistema operativo</span><Link href={roleAlerts[user.role]||`/${user.role}/dashboard`} className="relative rounded-xl border border-slate-200 bg-white p-2.5 text-slate-600 hover:bg-slate-50"><Icons.bell className="h-5 w-5"/></Link><div className="hidden text-right sm:block"><p className="text-sm font-bold">{user.name}</p><p className="text-xs text-slate-400">{user.email}</p></div></div></div></header>
      <main className="p-4 sm:p-6 lg:p-8 xl:p-10"><div className="mx-auto max-w-[1500px]"><div className="mb-7 flex flex-col gap-4 md:flex-row md:items-end md:justify-between"><div><h1 className="text-2xl font-black tracking-tight text-[#081126] sm:text-3xl">{title}</h1>{subtitle&&<p className="mt-1 max-w-3xl text-sm text-slate-500 sm:text-base">{subtitle}</p>}</div>{actions&&<div className="flex flex-wrap gap-3">{actions}</div>}</div>{children}</div></main>
    </div>
  </div>
}
