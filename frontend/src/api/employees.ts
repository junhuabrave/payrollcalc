import client from './client'
import type { Employee, PayAdvance } from '../types'

export const employeesApi = {
  list: (companyId: number, params?: { shop_id?: number; employee_type?: string; active_only?: boolean }) =>
    client.get<Employee[]>(`/api/v1/companies/${companyId}/employees`, { params }).then((r) => r.data),

  get: (id: number) => client.get<Employee>(`/api/v1/employees/${id}`).then((r) => r.data),

  create: (companyId: number, data: Partial<Employee> & { employee_code: string; employee_type: string; start_date: string; first_name: string; last_name: string }) =>
    client.post<Employee>(`/api/v1/companies/${companyId}/employees`, data).then((r) => r.data),

  update: (id: number, data: Partial<Employee>) =>
    client.patch<Employee>(`/api/v1/employees/${id}`, data).then((r) => r.data),

  offboard: (id: number, end_date: string) =>
    client.post<Employee>(`/api/v1/employees/${id}/offboard`, { end_date }).then((r) => r.data),

  listAdvances: (id: number) =>
    client.get<PayAdvance[]>(`/api/v1/employees/${id}/advances`).then((r) => r.data),

  createAdvance: (id: number, data: { advance_date: string; amount: string; notes?: string }) =>
    client.post<PayAdvance>(`/api/v1/employees/${id}/advances`, data).then((r) => r.data),
}
