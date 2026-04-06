import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { UserPlus } from 'lucide-react'
import PageHeader from '../components/layout/PageHeader'
import EmployeeForm from '../components/employees/EmployeeForm'
import { employeesApi } from '../api/employees'
import { companiesApi } from '../api/companies'
import type { Employee } from '../types'

const COMPANY_ID = 1

const TYPE_LABELS: Record<string, string> = {
  FULL_TIME: 'Full Time',
  PART_TIME: 'Part Time',
  MANAGER: 'Manager',
}

export default function Employees() {
  const [showForm, setShowForm] = useState(false)
  const [typeFilter, setTypeFilter] = useState('')
  const qc = useQueryClient()

  const { data: employees = [], isLoading } = useQuery({
    queryKey: ['employees', COMPANY_ID, typeFilter],
    queryFn: () => employeesApi.list(COMPANY_ID, typeFilter ? { employee_type: typeFilter } : undefined),
  })
  const { data: shops = [] } = useQuery({ queryKey: ['shops', COMPANY_ID], queryFn: () => companiesApi.listShops(COMPANY_ID) })

  const create = useMutation({
    mutationFn: (data: Partial<Employee>) => employeesApi.create(COMPANY_ID, data as any),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['employees'] }); setShowForm(false) },
  })

  const shopMap = Object.fromEntries(shops.map((s) => [s.id, s.name]))

  return (
    <div>
      <PageHeader
        title="Employees"
        subtitle="Manage your workforce"
        actions={
          <button onClick={() => setShowForm(true)} className="flex items-center gap-1.5 px-3 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700">
            <UserPlus size={15} /> Onboard
          </button>
        }
      />
      <div className="p-6">
        <div className="mb-4 flex items-center gap-3">
          <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="border border-gray-300 rounded-md px-2 py-1.5 text-sm">
            <option value="">All types</option>
            <option value="FULL_TIME">Full Time</option>
            <option value="PART_TIME">Part Time</option>
            <option value="MANAGER">Manager</option>
          </select>
          <span className="text-sm text-gray-500">{employees.length} employees</span>
        </div>

        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          {isLoading ? (
            <div className="p-8 text-center text-sm text-gray-500">Loading…</div>
          ) : employees.length === 0 ? (
            <div className="p-8 text-center text-sm text-gray-500">No employees found.</div>
          ) : (
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-2.5 font-medium text-gray-600">Code</th>
                  <th className="text-left px-4 py-2.5 font-medium text-gray-600">Name</th>
                  <th className="text-left px-4 py-2.5 font-medium text-gray-600">Type</th>
                  <th className="text-left px-4 py-2.5 font-medium text-gray-600">Shop</th>
                  <th className="text-right px-4 py-2.5 font-medium text-gray-600">Salary / Rate</th>
                  <th className="text-left px-4 py-2.5 font-medium text-gray-600">Start Date</th>
                  <th className="text-left px-4 py-2.5 font-medium text-gray-600">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {employees.map((emp) => (
                  <tr key={emp.id} className="hover:bg-gray-50">
                    <td className="px-4 py-2.5 font-mono text-xs text-gray-500">{emp.employee_code}</td>
                    <td className="px-4 py-2.5">
                      <Link to={`/employees/${emp.id}`} className="font-medium text-brand-600 hover:underline">
                        {emp.first_name} {emp.last_name}
                      </Link>
                    </td>
                    <td className="px-4 py-2.5 text-gray-700">{TYPE_LABELS[emp.employee_type] || emp.employee_type}</td>
                    <td className="px-4 py-2.5 text-gray-500">{emp.shop_id ? shopMap[emp.shop_id] || '—' : '—'}</td>
                    <td className="px-4 py-2.5 text-right font-mono text-gray-700">
                      {emp.employee_type !== 'PART_TIME'
                        ? emp.monthly_salary ? `£${Number(emp.monthly_salary).toLocaleString('en-GB', { minimumFractionDigits: 2 })}/mo` : '—'
                        : emp.hourly_rate ? `£${Number(emp.hourly_rate).toFixed(2)}/hr` : 'Min wage'}
                    </td>
                    <td className="px-4 py-2.5 text-gray-500">{emp.start_date}</td>
                    <td className="px-4 py-2.5">
                      <span className={`inline-flex px-2 py-0.5 rounded text-xs font-medium ${emp.is_active ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-500'}`}>
                        {emp.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {showForm && (
        <EmployeeForm
          shops={shops}
          onSubmit={async (data) => { await create.mutateAsync(data) }}
          onClose={() => setShowForm(false)}
        />
      )}
    </div>
  )
}
