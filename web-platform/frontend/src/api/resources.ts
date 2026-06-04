import { getJson, postJson } from './http'

export const getResourceSummary = () => getJson<any>('/api/resources/summary')
export const getSyncEvents = () => getJson<any[]>('/api/resources/sync-events')
export const requestGraphRegenerate = (confirm = false) => postJson<any>('/api/graph/regenerate', { confirm })
export const requestGraphGenerateInstance = (confirm = false) => postJson<any>('/api/graph/generate-instance', { confirm })
export const getGraphGenerationCandidates = () => getJson<any[]>('/api/graph/generation-candidates')
export const requestSyncOnce = (confirm = false) => postJson<any>('/api/sync/mysql-once', { confirm })
export const requestTaskEquipmentSyncDemo = (confirm = false) => postJson<any>('/api/sync/task-equipment-demo', { confirm })
