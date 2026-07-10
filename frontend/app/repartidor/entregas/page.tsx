'use client'

import { useEffect, useState } from 'react'
import DashboardShell from '@/components/DashboardShell'
import SectionCard from '@/components/SectionCard'
import PackageTable from '@/components/PackageTable'
import { api, Package } from '@/lib/api'

export default function Page() {
  const [rows, setRows] = useState<Package[]>([])
  useEffect(() => {
    api('/packages/my').then((packages: Package[]) => setRows(packages.filter((item) => item.status === 'En ruta')))
  }, [])

  return (
    <DashboardShell title="Confirmar entregas" subtitle="Cierra únicamente visitas de paquetes que ya iniciaron su recorrido.">
      <SectionCard title={`${rows.length} visitas activas`} description="Cada confirmación crea un intento de entrega, actualiza el timeline y notifica al cliente.">
        <PackageTable
          packages={rows}
          detailBase="/paquetes"
          compact
          action={(pkg) => <a href={`/repartidor/entrega/${pkg.id}`} className="btn-cyan">Registrar visita</a>}
        />
      </SectionCard>
    </DashboardShell>
  )
}
