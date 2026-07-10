'use client'

import { useState } from 'react'
import Link from 'next/link'
import { login } from '@/lib/api'
import { Icons } from '@/components/icons'

export default function Page() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const data = await login(email.trim(), password)
      location.href = `/${data.user.role}/dashboard`
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-[#081126] p-4 sm:p-8">
      <div className="mx-auto grid min-h-[calc(100vh-64px)] max-w-6xl overflow-hidden rounded-[32px] bg-white shadow-2xl lg:grid-cols-[.9fr_1.1fr]">
        <section className="relative hidden overflow-hidden bg-[#0c1935] p-12 text-white lg:flex lg:flex-col lg:justify-between">
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_10%_10%,rgba(34,211,238,.25),transparent_30%),radial-gradient(circle_at_90%_90%,rgba(14,165,233,.2),transparent_35%)]" />
          <Link href="/" className="relative text-2xl font-black">
            Pack<span className="text-cyan-300">IA</span> Express
          </Link>
          <div className="relative">
            <p className="text-sm font-black uppercase tracking-[.18em] text-cyan-300">Portal operativo</p>
            <h1 className="mt-4 text-5xl font-black leading-tight">Cada usuario ve exactamente lo que necesita.</h1>
            <p className="mt-5 max-w-md text-slate-300">
              Clientes gestionan envíos, operadores automatizan, repartidores entregan y administradores supervisan.
            </p>
            <div className="mt-8 space-y-3">
              {['Acceso por roles', 'Trazabilidad completa', 'Automatización multiagente', 'Chatbot con herramientas seguras'].map((item) => (
                <p key={item} className="flex items-center gap-3 text-sm">
                  <span className="grid h-6 w-6 place-items-center rounded-full bg-cyan-400 text-[#081126]">
                    <Icons.check className="h-4 w-4" />
                  </span>
                  {item}
                </p>
              ))}
            </div>
          </div>
          <p className="relative text-xs text-slate-500">UPAO · Automatización Inteligente de Procesos · 2026</p>
        </section>

        <section className="flex items-center justify-center p-6 sm:p-12">
          <form onSubmit={submit} className="w-full max-w-md">
            <Link href="/" className="text-xl font-black lg:hidden">
              Pack<span className="text-cyan-500">IA</span> Express
            </Link>
            <p className="mt-8 text-sm font-black uppercase tracking-[.18em] text-cyan-600">Bienvenido</p>
            <h2 className="mt-2 text-4xl font-black tracking-tight text-[#081126]">Iniciar sesión</h2>
            <p className="mt-2 text-slate-500">Ingresa con las credenciales asignadas a tu rol.</p>

            {error && <div className="mt-5 rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-bold text-red-700">{error}</div>}

            <div className="mt-7 space-y-4">
              <label>
                <span className="label">Correo electrónico</span>
                <input
                  type="email"
                  autoComplete="username"
                  className="field"
                  placeholder="nombre@empresa.com"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </label>
              <label>
                <span className="label">Contraseña</span>
                <input
                  type="password"
                  autoComplete="current-password"
                  className="field"
                  placeholder="Ingresa tu contraseña"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                />
              </label>
              <button disabled={loading} className="btn-cyan w-full py-3.5">
                {loading ? 'Validando...' : 'Ingresar al portal'} <Icons.arrow className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-6 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
              <p className="font-bold text-slate-800">Acceso seguro por rol</p>
              <p className="mt-1">Las cuentas de prueba no se muestran públicamente en esta pantalla.</p>
            </div>

            <p className="mt-7 text-center text-sm text-slate-500">
              ¿Eres nuevo? <Link href="/register" className="font-bold text-sky-700">Crear cuenta de cliente</Link>
            </p>
          </form>
        </section>
      </div>
    </main>
  )
}
