import client from './client'
import type { PayrollPeriod, PayrollRecord } from '../types'

export const payrollApi = {
  listPeriods: (companyId: number) =>
    client.get<PayrollPeriod[]>(`/api/v1/companies/${companyId}/payroll-periods`).then((r) => r.data),

  createPeriod: (companyId: number, data: { year: number; month: number }) =>
    client.post<PayrollPeriod>(`/api/v1/companies/${companyId}/payroll-periods`, data).then((r) => r.data),

  getPeriod: (periodId: number) =>
    client.get<PayrollPeriod>(`/api/v1/payroll-periods/${periodId}`).then((r) => r.data),

  updateStatus: (periodId: number, status: string) =>
    client.patch<PayrollPeriod>(`/api/v1/payroll-periods/${periodId}`, { status }).then((r) => r.data),

  listRecords: (periodId: number) =>
    client.get<PayrollRecord[]>(`/api/v1/payroll-periods/${periodId}/records`).then((r) => r.data),

  calculate: (periodId: number) =>
    client.post<PayrollRecord[]>(`/api/v1/payroll-periods/${periodId}/calculate`).then((r) => r.data),

  overrideRecord: (periodId: number, employeeId: number, data: Partial<PayrollRecord>) =>
    client.put<PayrollRecord>(`/api/v1/payroll-periods/${periodId}/records/${employeeId}`, data).then((r) => r.data),

  exportUrl: (periodId: number) =>
    `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/api/v1/payroll-periods/${periodId}/export`,
}
