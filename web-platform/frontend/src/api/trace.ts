import { getJson } from './http'

export const getTraceTasks = () => getJson<any[]>('/api/trace/tasks')
export const getTaskTrace = (taskId = 'TASK-SRC-003') => getJson<any>(`/api/trace/task/${encodeURIComponent(taskId)}`)
export const getTraceProducts = (versionId = '') => getJson<any>(`/api/trace/products${versionId ? `?version_id=${encodeURIComponent(versionId)}` : ''}`)
export const getProductTrace = (productId: string, versionId = '') => getJson<any>(`/api/trace/product/${encodeURIComponent(productId)}${versionId ? `?version_id=${encodeURIComponent(versionId)}` : ''}`)
export const traceImageUrl = (objectId: string) => `/api/trace/image/${encodeURIComponent(objectId)}`
