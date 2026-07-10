'use client'
import { Icons } from './icons'

const stages = [
  {status:'Registrado',label:'Solicitud',detail:'Envío creado por el cliente'},
  {status:'Recibido en almacén',label:'Recepción',detail:'Ingreso físico confirmado'},
  {status:'Validado',label:'Validación',detail:'Peso y dimensiones verificados'},
  {status:'Clasificado',label:'Clasificación',detail:'Tamaño, canal y cumplimiento'},
  {status:'Ruta asignada',label:'Planificación',detail:'Ruta y tiempo calculados'},
  {status:'Pendiente de pago',label:'Pago',detail:'Tarifa final confirmada'},
  {status:'Asignado a repartidor',label:'Asignación',detail:'Repartidor seleccionado'},
  {status:'Listo para despacho',label:'Despacho',detail:'Preparado para salir'},
  {status:'En ruta',label:'Distribución',detail:'Recorrido de entrega'},
  {status:'Entregado',label:'Cierre',detail:'Entrega confirmada'},
]
const indexMap:Record<string,number>=Object.fromEntries(stages.map((s,i)=>[s.status,i]))
indexMap['No entregado']=8
indexMap['Requiere revisión']=3
indexMap['Retenido']=3
indexMap['Devuelto a almacén']=1
indexMap['Cancelado']=0

export default function WorkflowProgress({status,compact=false}:{status:string;compact?:boolean}){
  const active=indexMap[status]??0
  return <div className={compact?'space-y-2':'grid gap-2 md:grid-cols-3 xl:grid-cols-10'}>{stages.map((stage,i)=>{
    const done=i<active || status==='Entregado'; const current=i===active && status!=='Entregado';
    return <div key={stage.status} className={`relative rounded-2xl border p-3 ${done?'border-emerald-200 bg-emerald-50':current?'border-cyan-300 bg-cyan-50 shadow-sm':'border-slate-200 bg-white'}`}>
      <div className="flex items-center gap-2"><span className={`grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-black ${done?'bg-emerald-600 text-white':current?'bg-cyan-400 text-[#081126]':'bg-slate-100 text-slate-400'}`}>{done?<Icons.check className="h-4 w-4"/>:i+1}</span><p className={`text-xs font-black ${done?'text-emerald-800':current?'text-cyan-900':'text-slate-500'}`}>{stage.label}</p></div>
      {!compact&&<p className="mt-2 text-[11px] leading-4 text-slate-500">{stage.detail}</p>}
    </div>
  })}</div>
}
