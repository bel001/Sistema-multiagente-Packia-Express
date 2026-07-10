'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Icons } from './icons'
export default function HeroTracking(){const[code,setCode]=useState('');const router=useRouter();return <form onSubmit={e=>{e.preventDefault();if(code.trim())router.push(`/tracking?code=${encodeURIComponent(code.trim().toUpperCase())}`)}} className="mt-8 flex max-w-xl flex-col gap-2 rounded-2xl border border-white/15 bg-white/10 p-2 backdrop-blur sm:flex-row"><div className="flex flex-1 items-center gap-2 px-3"><Icons.search className="h-5 w-5 text-cyan-300"/><input value={code} onChange={e=>setCode(e.target.value.toUpperCase())} className="w-full bg-transparent py-3 text-white outline-none placeholder:text-slate-400" placeholder="Ingresa tu código PKIA-XXXX"/></div><button className="rounded-xl bg-cyan-400 px-5 py-3 font-black text-[#081126]">Rastrear ahora</button></form>}
