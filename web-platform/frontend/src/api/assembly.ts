import { getJson, postJson } from './http'

export const getAssemblyDashboard = () => getJson<any>('/api/assembly/dashboard')
export const refreshAssemblySamples = () => postJson<any>('/api/assembly/refresh-samples', {})
