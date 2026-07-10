export const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export type User = { id:number; name:string; email:string; role:string; phone?:string; is_active?:boolean; created_at?:string }
export type Package = {
  id:number; code:string; customer_id?:number; recipient_name?:string; recipient_phone?:string;
  origin_address?:string; destination_address?:string; destination_city:string; origin_city:string;
  status:string; priority:string; content_type?:string; classification?:string; dispatch_channel?:string;
  distance_km?:number; estimated_time?:string; route_source?:string; volume?:number; weight?:number;
  length?:number; width?:number; height?:number; assigned_driver_id?:number;
  quoted_price_pen?:number; final_price_pen?:number; pricing_status?:string; pricing_details_json?:any;
  payment_status?:string; payment_method?:string; paid_at?:string;
  requires_review?:boolean; review_reason?:string; automation_stage?:string; created_at?:string; updated_at?:string;
}
export type Notification = {id:number;package_id?:number;message:string;read:boolean;created_at:string}
export type Ticket = {id:number;package_id?:number;reason:string;description:string;status:string;created_at:string;user_id:number}

export type AutomationRun = {id:number;package_id:number;thread_id:string;status:string;current_stage?:string;started_by_id?:number;result_json?:any;error_message?:string;started_at:string;completed_at?:string}
export type HumanReview = {id:number;package_id:number;automation_run_id?:number;stage:string;reason:string;risk_level:string;status:string;requested_at:string;reviewed_by_id?:number;reviewed_at?:string;note?:string;package?:Package}
export type DeliveryAttempt = {id:number;package_id:number;driver_id:number;attempt_number:number;outcome:string;receiver_name?:string;failure_reason?:string;observation?:string;evidence_reference?:string;created_at:string}

export function getToken() { if (typeof window === 'undefined') return ''; return localStorage.getItem('token') || '' }
export function getUser(): User | null { if (typeof window === 'undefined') return null; const u = localStorage.getItem('user'); try{return u ? JSON.parse(u) : null}catch{return null} }
export function logout() { localStorage.removeItem('token'); localStorage.removeItem('user'); location.href = '/login' }

export async function api(path: string, options: RequestInit = {}) {
  const headers: Record<string, string> = { ...(options.headers as any) }
  if (!(options.body instanceof FormData)) headers['Content-Type'] = headers['Content-Type'] || 'application/json'
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const res = await fetch(`${API_URL}${path}`, { ...options, headers, cache: 'no-store' })
  if (!res.ok) {
    let msg = `Error ${res.status}`
    try { const j = await res.json(); msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail || j) } catch {}
    if (res.status === 401 && typeof window !== 'undefined' && path !== '/auth/login') {
      localStorage.removeItem('token'); localStorage.removeItem('user')
    }
    throw new Error(msg)
  }
  if (res.status === 204) return null
  return res.json()
}

export async function login(email:string, password:string) {
  const body = new URLSearchParams(); body.set('username', email); body.set('password', password)
  const res = await fetch(`${API_URL}/auth/login`, { method:'POST', body, headers: { 'Content-Type': 'application/x-www-form-urlencoded' } })
  if (!res.ok) throw new Error('Credenciales incorrectas')
  const data = await res.json(); localStorage.setItem('token', data.access_token); localStorage.setItem('user', JSON.stringify(data.user)); return data
}

export const formatDate = (value?:string) => value ? new Intl.DateTimeFormat('es-PE',{dateStyle:'medium',timeStyle:'short'}).format(new Date(value)) : '—'
export const currency = (value?:number) => new Intl.NumberFormat('es-PE',{style:'currency',currency:'PEN'}).format(value || 0)
