'use client'

export default function AgentLogCard({ log }: { log:any }) {
  const status = log.status === 'success' ? 'text-green-700 bg-green-50' : log.status === 'review' ? 'text-yellow-800 bg-yellow-50' : 'text-slate-700 bg-slate-50'
  return <div className="bg-white rounded-2xl border p-4 shadow-sm">
    <div className="flex items-start justify-between gap-3"><b>{log.agent_name}</b><span className={`rounded-full px-2 py-1 text-xs font-bold ${status}`}>{log.status}</span></div>
    <p className="text-sm text-slate-500 mt-1">{log.duration_ms} ms · paquete #{log.package_id || 'N/A'}</p>
    <details className="mt-3 text-xs text-slate-600"><summary className="cursor-pointer font-semibold">Ver entrada/salida</summary><pre className="mt-2 overflow-auto bg-slate-50 rounded-xl p-3">{JSON.stringify({input:log.input_json, output:log.output_json}, null, 2)}</pre></details>
  </div>
}
