import { getJson } from './http'

export const getAssemblyDashboard = () => getJson<any>('/api/assembly/dashboard')
