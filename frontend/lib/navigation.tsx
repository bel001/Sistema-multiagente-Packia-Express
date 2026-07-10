import { Icons } from '@/components/icons'

export type NavItem = { label:string; href:string; icon:any; section?:string }

export const roleNavigation: Record<string, NavItem[]> = {
  cliente: [
    {label:'Inicio',href:'/cliente/dashboard',icon:Icons.home,section:'Mi cuenta'},
    {label:'Crear envío',href:'/cliente/crear-envio',icon:Icons.plusBox},
    {label:'Mis paquetes',href:'/cliente/mis-paquetes',icon:Icons.package},
    {label:'Rastrear paquete',href:'/cliente/rastrear',icon:Icons.search},
    {label:'Cotizar envío',href:'/cliente/cotizar',icon:Icons.calculator},
    {label:'Notificaciones',href:'/cliente/notificaciones',icon:Icons.bell,section:'Atención'},
    {label:'Reclamos y soporte',href:'/cliente/reclamos',icon:Icons.ticket},
    {label:'Asistente PackIA',href:'/cliente/chatbot',icon:Icons.chat},
    {label:'Mi perfil',href:'/cliente/perfil',icon:Icons.user,section:'Configuración'},
  ],
  operador: [
    {label:'Inicio operativo',href:'/operador/dashboard',icon:Icons.home,section:'Operación'},
    {label:'Recepción de paquetes',href:'/operador/recepcion',icon:Icons.inbox},
    {label:'Validar dimensiones',href:'/operador/validacion',icon:Icons.scan},
    {label:'Clasificación automática',href:'/operador/clasificacion',icon:Icons.workflow},
    {label:'Revisión humana',href:'/operador/revision',icon:Icons.shield,section:'Control'},
    {label:'Incidencias',href:'/operador/incidencias',icon:Icons.warning},
    {label:'Historial operativo',href:'/operador/historial',icon:Icons.history},
  ],
  repartidor: [
    {label:'Resumen del día',href:'/repartidor/dashboard',icon:Icons.home,section:'Entregas'},
    {label:'Ruta del día',href:'/repartidor/ruta',icon:Icons.route},
    {label:'Paquetes asignados',href:'/repartidor/paquetes',icon:Icons.package},
    {label:'Confirmar entregas',href:'/repartidor/entregas',icon:Icons.check},
    {label:'Intentos fallidos',href:'/repartidor/fallidos',icon:Icons.warning},
    {label:'Historial',href:'/repartidor/historial',icon:Icons.history,section:'Cuenta'},
    {label:'Mi perfil',href:'/repartidor/perfil',icon:Icons.user},
  ],
  admin: [
    {label:'Dashboard general',href:'/admin/dashboard',icon:Icons.home,section:'Supervisión'},
    {label:'Gestión de paquetes',href:'/admin/paquetes',icon:Icons.package},
    {label:'Centro de automatización',href:'/admin/automatizacion',icon:Icons.workflow},
    {label:'Revisión humana',href:'/admin/revision',icon:Icons.shield},
    {label:'Usuarios y roles',href:'/admin/usuarios',icon:Icons.users,section:'Administración'},
    {label:'Chatbot y conversaciones',href:'/admin/chatbot',icon:Icons.chat},
    {label:'Métricas y ROI',href:'/admin/roi',icon:Icons.chart},
    {label:'Auditoría',href:'/admin/auditoria',icon:Icons.history,section:'Gobernanza'},
    {label:'Configuración',href:'/admin/configuracion',icon:Icons.settings},
    {label:'Seguridad',href:'/admin/seguridad',icon:Icons.shield},
  ],
}
