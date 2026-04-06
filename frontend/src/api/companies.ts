import client from './client'
import type { Company, Shop } from '../types'

export const companiesApi = {
  list: () => client.get<Company[]>('/api/v1/companies').then((r) => r.data),
  get: (id: number) => client.get<Company>(`/api/v1/companies/${id}`).then((r) => r.data),
  create: (data: { name: string; country?: string }) =>
    client.post<Company>('/api/v1/companies', data).then((r) => r.data),

  listShops: (companyId: number) =>
    client.get<Shop[]>(`/api/v1/companies/${companyId}/shops`).then((r) => r.data),
  createShop: (companyId: number, data: { name: string; location?: string }) =>
    client.post<Shop>(`/api/v1/companies/${companyId}/shops`, data).then((r) => r.data),
  updateShop: (shopId: number, data: Partial<Shop>) =>
    client.patch<Shop>(`/api/v1/shops/${shopId}`, data).then((r) => r.data),
}
