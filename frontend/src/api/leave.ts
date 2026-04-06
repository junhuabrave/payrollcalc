import client from './client'
import type { LeaveBalance, LeaveTransaction } from '../types'

export const leaveApi = {
  getBalances: (employeeId: number) =>
    client.get<LeaveBalance[]>(`/api/v1/employees/${employeeId}/leave-balances`).then((r) => r.data),

  getTransactions: (employeeId: number) =>
    client.get<LeaveTransaction[]>(`/api/v1/employees/${employeeId}/leave-transactions`).then((r) => r.data),

  addTransaction: (employeeId: number, data: { transaction_date: string; days_delta: string; transaction_type?: string; notes?: string }) =>
    client.post<LeaveTransaction>(`/api/v1/employees/${employeeId}/leave-transactions`, data).then((r) => r.data),

  triggerSettlement: (employeeId: number) =>
    client.post(`/api/v1/employees/${employeeId}/leave-settlement`).then((r) => r.data),
}
