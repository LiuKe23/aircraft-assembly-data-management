import { getJson } from './http'

export const getTraceTasks = () => getJson<any[]>('/api/trace/tasks')
export const getTaskTrace = (taskId = 'TASK-SRC-003') => getJson<any>(`/api/trace/task/${encodeURIComponent(taskId)}`)
export const traceImageUrl = (objectId: string) => `/api/trace/image/${encodeURIComponent(objectId)}`
