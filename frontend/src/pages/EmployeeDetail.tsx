import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ChevronLeft } from 'lucide-react'
import PageHeader from '../components/layout/PageHeader'
import { employeesApi } from '../api/employees'
import { leaveApi } from '../api/leave'
import { companiesApi } from '../api/companies'
import EmployeeForm from '../components/employees/EmployeeForm'
import type { Employee } from '../types'

const COMPANY_ID = 1
const TABS = ['Profile', 'Leave', 'Advances'] as const

export default function EmployeeDetail() {
  const { id } = useParams<{ id: string }>()
  const empId = Number(id)
  const [tab, setTab] = useState<typeof TABS[number]>('Profile')
  const [showEdit, setShowEdit] = useState(false)
  const qc = useQueryClient()

  const { data: emp, isLoading } = useQuery({ queryKey: ['employee', empId], queryFn: () => employeesApi.get(empId) })
  const { data: shops = [] } = useQuery({ queryKey: ['shops', COMPANY_ID], queryFn: () => companiesApi.listShops(COMPANY_ID) })
  const { data: balances = [] } = useQuery({ queryKey: ['leave-balances', empId], queryFn: () => leaveApi.getBalances(empId), enabled: tab === 'Leave' })
  const { data: txns = [] } = useQuery({ queryKey: ['leave-txns', empId], queryFn: () => leaveApi.getTransactions(empId), enabled: tab === 'Leave' })
  const { data: advances = [] } = useQuery({ queryKey: ['advances', empId], queryFn: () => employeesApi.listAdvances(empId), enabled: tab === 'Advances' })

  const update = useMutation({
    mutationFn: (data: Partial<Employee>) => employeesApi.update(empId, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['employee', empId] }); setShowEdit(false) },
  })

  if (isLoading || !emp) return <div className="p-8 text-sm text-gray-500">Loading…</div>

  const shopMap = Object.fromEntries(shops.map((s) => [s.id, s.name]))

  return (
    <div>
      <PageHeader
        title={`${emp.first_name} ${emp.last_name}`}
        subtitle={`${emp.employee_code} · ${emp.employee_type.replace('_', ' ')}`}
        actions={
          <button onClick={() => setShowEdit(true)} className="px-3 py-1.5 text-sm border border-gray-300 rounded-md hover:bg-gray-50">Edit</button>
        }
      />

      <div className="border-b border-gray-200 bg-white px-6">
        <div className="flex gap-0">
          {TABS.map((t) => (
            <button key={t} onClick={() => setTab(t)}
              className={`px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${tab === t ? 'border-brand-600 text-brand-700' : 'border-transparent text-gray-500 hover:text-gray-700'}`}>
              {t}
            </button>
          ))}
        </div>
      </div>

      <div className="p-6">
        {tab === 'Profile' && (
          <div className="bg-white rounded-lg border border-gray-200 p-6 max-w-xl space-y-3">
            {[
              ['Employee Code', emp.employee_code],
              ['Type', emp.employee_type.replace('_', ' ')],
              ['Shop', emp.shop_id ? shopMap[emp.shop_id] || '—' : '—'],
              ['Start Date', emp.start_date],
              ['End Date', emp.end_date || '—'],
              ['Monthly Salary', emp.monthly_salary ? `£${Number(emp.monthly_salary).toLocaleString('en-GB', { minimumFractionDigits: 2 })}` : '—'],
              ['Hourly Rate', emp.hourly_rate ? `£${Number(emp.hourly_rate).toFixed(2)}` : '—'],
              ['Annual Leave', `${emp.annual_leave_days} days`],
              ['Status', emp.is_active ? 'Active' : 'Inactive'],
            ].map(([label, value]) => (
              <div key={label} className="flex justify-between text-sm border-b border-gray-50 pb-2">
                <span className="text-gray-500">{label}</span>
                <span className="font-medium text-gray-900">{value}</span>
              </div>
            ))}
          </div>
        )}

        {tab === 'Leave' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-gray-900">Leave Balances</h3>
            {balances.length === 0 ? <p className="text-sm text-gray-500">No leave balances.</p> : (
              <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 border-b border-gray-200">
                    <tr>
                      <th className="text-left px-4 py-2 font-medium text-gray-600">Year Start</th>
                      <th className="text-right px-4 py-2 font-medium text-gray-600">Total</th>
                      <th className="text-right px-4 py-2 font-medium text-gray-600">Taken</th>
                      <th className="text-right px-4 py-2 font-medium text-gray-600">Remaining</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {balances.map((b) => (
                      <tr key={b.id}>
                        <td className="px-4 py-2">{b.leave_year_start}</td>
                        <td className="px-4 py-2 text-right">{b.total_days}d</td>
                        <td className="px-4 py-2 text-right">{Number(b.days_taken).toFixed(1)}d</td>
                        <td className={`px-4 py-2 text-right font-medium ${Number(b.days_remaining) < 0 ? 'text-red-600' : 'text-green-700'}`}>
                          {Number(b.days_remaining).toFixed(1)}d
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <h3 className="text-sm font-semibold text-gray-900 mt-4">Transactions</h3>
            {txns.length === 0 ? <p className="text-sm text-gray-500">No transactions.</p> : (
              <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 border-b border-gray-200">
                    <tr>
                      <th className="text-left px-4 py-2 font-medium text-gray-600">Date</th>
                      <th className="text-left px-4 py-2 font-medium text-gray-600">Type</th>
                      <th className="text-right px-4 py-2 font-medium text-gray-600">Days</th>
                      <th className="text-left px-4 py-2 font-medium text-gray-600">Notes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {txns.map((t) => (
                      <tr key={t.id}>
                        <td className="px-4 py-2">{t.transaction_date}</td>
                        <td className="px-4 py-2 text-gray-500">{t.transaction_type}</td>
                        <td className={`px-4 py-2 text-right font-medium ${Number(t.days_delta) < 0 ? 'text-red-600' : 'text-green-700'}`}>
                          {Number(t.days_delta) > 0 ? '+' : ''}{Number(t.days_delta).toFixed(1)}
                        </td>
                        <td className="px-4 py-2 text-gray-500">{t.notes || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {tab === 'Advances' && (
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-gray-900">Pay Advances</h3>
            {advances.length === 0 ? <p className="text-sm text-gray-500">No advances recorded.</p> : (
              <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 border-b border-gray-200">
                    <tr>
                      <th className="text-left px-4 py-2 font-medium text-gray-600">Date</th>
                      <th className="text-right px-4 py-2 font-medium text-gray-600">Amount</th>
                      <th className="text-right px-4 py-2 font-medium text-gray-600">Repaid</th>
                      <th className="text-right px-4 py-2 font-medium text-gray-600">Outstanding</th>
                      <th className="text-left px-4 py-2 font-medium text-gray-600">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {advances.map((a) => (
                      <tr key={a.id}>
                        <td className="px-4 py-2">{a.advance_date}</td>
                        <td className="px-4 py-2 text-right">£{Number(a.amount).toFixed(2)}</td>
                        <td className="px-4 py-2 text-right">£{Number(a.amount_repaid).toFixed(2)}</td>
                        <td className="px-4 py-2 text-right font-medium text-orange-600">
                          £{(Number(a.amount) - Number(a.amount_repaid)).toFixed(2)}
                        </td>
                        <td className="px-4 py-2">
                          <span className={`inline-flex px-2 py-0.5 rounded text-xs font-medium ${a.is_fully_repaid ? 'bg-green-100 text-green-800' : 'bg-orange-100 text-orange-800'}`}>
                            {a.is_fully_repaid ? 'Repaid' : 'Outstanding'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>

      {showEdit && (
        <EmployeeForm
          shops={shops}
          onSubmit={async (data) => { await update.mutateAsync(data) }}
          onClose={() => setShowEdit(false)}
          initial={emp}
          isEdit
        />
      )}
    </div>
  )
}
