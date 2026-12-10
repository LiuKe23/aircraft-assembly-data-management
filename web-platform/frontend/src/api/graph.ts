import { getJson, postJson } from './http'

export const queryGraph = (payload: any) => postJson<any>('/api/graph/query', payload)
export const getNodeDetail = (nodeId: string) => getJson<any>(`/api/graph/node/${encodeURIComponent(nodeId)}`)
export const getGraphOptions = () => getJson<any[]>('/api/graph/options')
export const getGraphLabels = () => getJson<string[]>('/api/graph/labels')
export const getGraphRelations = () => getJson<string[]>('/api/graph/relations')
