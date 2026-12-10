import { getJson, postJson } from './http'

export const getPlanningObjects = (productId?: string) =>
  getJson<any>(`/api/planning/objects${productId ? `?product_id=${encodeURIComponent(productId)}` : ''}`)
export const getPlanningContext = (objectId: string) =>
  getJson<any>(`/api/planning/objects/${encodeURIComponent(objectId)}/context`)
export const getPlanningFacts = (objectId?: string, status = 'PENDING') => {
  const params = new URLSearchParams({ status })
  if (objectId) params.set('object_id', objectId)
  return getJson<any>(`/api/planning/facts?${params.toString()}`)
}
export const reviewPlanningFact = (factId: string, body: unknown) =>
  postJson<any>(`/api/planning/facts/${encodeURIComponent(factId)}/review`, body)
export const refreshPlanningResource = (equipmentId: string, body: unknown) =>
  postJson<any>(`/api/planning/resources/${encodeURIComponent(equipmentId)}/refresh`, body)
export const createPlanningSnapshot = (body: unknown) => postJson<any>('/api/planning/snapshots', body)
export const getPlanningProvenance = (kind: string, id: string) =>
  getJson<any>(`/api/planning/provenance/${encodeURIComponent(kind)}/${encodeURIComponent(id)}`)
