import { getJson } from './http'

export const getSystemStatus = () => getJson<any>('/api/system/status')
