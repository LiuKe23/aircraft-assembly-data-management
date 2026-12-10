import { getJson, postJson } from './http'

export const getResourceSummary = () => getJson<any>('/api/resources/summary')
export const getSyncEvents = () => getJson<any[]>('/api/resources/sync-events')
export const getConsistencyCheck = (batchId = '') => getJson<any>(
  `/api/resources/consistency-check${batchId ? `?batch_id=${encodeURIComponent(batchId)}` : ''}`
)
export const getIngestBatches = (limit = 30) => getJson<any[]>(`/api/ingest/batches?limit=${limit}`)
export const getProjectionStatus = (versionId = '') => getJson<any>(
  `/api/graph/projection-status${versionId ? `?version_id=${encodeURIComponent(versionId)}` : ''}`
)
export const requestGraphRegenerate = (versionId: string, confirm = false) => postJson<any>(
  '/api/graph/regenerate',
  { confirm, version_id: versionId }
)
export const requestSyncOnce = (confirm = false) => postJson<any>('/api/sync/mysql-once', { confirm })
export const requestTaskEquipmentSyncDemo = (confirm = false) => postJson<any>('/api/sync/task-equipment-demo', { confirm })
