import client from './client'
import type { BonusThreshold, MinWageRate } from '../types'

export const configApi = {
  listMinWages: (companyId: number) =>
    client.get<MinWageRate[]>(`/api/v1/companies/${companyId}/config/minimum-wage`).then((r) => r.data),

  createMinWage: (companyId: number, data: { rate: string; effective_from: string; effective_to?: string }) =>
    client.post<MinWageRate>(`/api/v1/companies/${companyId}/config/minimum-wage`, data).then((r) => r.data),

  listBonusThresholds: (companyId: number) =>
    client.get<BonusThreshold[]>(`/api/v1/companies/${companyId}/config/bonus-thresholds`).then((r) => r.data),

  createBonusThreshold: (companyId: number, data: { shop_id?: number; revenue_threshold: string; bonus_amount: string }) =>
    client.post<BonusThreshold>(`/api/v1/companies/${companyId}/config/bonus-thresholds`, data).then((r) => r.data),

  updateBonusThreshold: (companyId: number, thresholdId: number, data: Partial<BonusThreshold>) =>
    client.patch<BonusThreshold>(`/api/v1/companies/${companyId}/config/bonus-thresholds/${thresholdId}`, data).then((r) => r.data),

  deleteBonusThreshold: (companyId: number, thresholdId: number) =>
    client.delete(`/api/v1/companies/${companyId}/config/bonus-thresholds/${thresholdId}`),
}
