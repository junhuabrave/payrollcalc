import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus } from 'lucide-react'
import PageHeader from '../components/layout/PageHeader'
import StatusBadge from '../components/shared/StatusBadge'
import MonthPicker from '../components/shared/MonthPicker'
import { payrollApi } from '../api/payroll'
import type { PeriodStatus } from '../types'

const COMPANY_ID = 1

export default function PayrollList() {
  const qc = useQueryClient()
  const today = new Date()
  const [newYear, setNewYear] = useState(today.getFullYear())
  const [newMonth, setNewMonth] = useState(today.getMonth() + 1)
  const [showCreate, setShowCreate] = useState(false)
  const [error, setError] = useState('')

  const { data: periods = [], isLoading } = useQuery({
    queryKey: ['periods', COMPANY_ID],
    queryFn: () => payrollApi.listPeriods(COMPANY_ID),
  })

  const create = useMutation({
    mutationFn: () => payrollApi.createPeriod(COMPANY_ID, { year: newYear, month: newMonth }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['periods'] }); setShowCreate(false); setError('') },
    onError: (e: Error) => setError(e.message),
  })

  return (
    <div>
      <PageHeader
        title="Payroll"
        subtitle="Monthly payroll periods"
        actions={
          <button onClick={() => setShowCreate(true)} className="flex items-center gap-1.5 px-3 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700">
            <Plus size={15} /> New Period
          </button>
        }
      />
      <div className="p-6">
        {showCreate && (
          <div className="bg-white rounded-lg border border-gray-200 p-4 mb-4 flex items-center gap-4">
            <span className="text-sm text-gray-700 font-medium">New Period:</span>
            <MonthPicker year={newYear} month={newMonth} onChange={(y, m) => { setNewYear(y); setNewMonth(m) }} />
            <button onClick={() => create.mutate()} disabled={create.isPending} className="px-3 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700 disabled:opacity-50">
              Create
            </button>
            <button onClick={() => { setShowCreate(false); setError('') }} className="text-sm text-gray-500 hover:text-gray-700">Cancel</button>
            {error && <span className="text-sm text-red-600">{error}</span>}
          </div>
        )}

        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          {isLoading ? (
            <div className="p-8 text-center text-sm text-gray-500">Loading…</div>
          ) : periods.length === 0 ? (
            <div className="p-8 text-center text-sm text-gray-500">No payroll periods yet.</div>
          ) : (
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-2.5 font-medium text-gray-600">Period</th>
                  <th className="text-left px-4 py-2.5 font-medium text-gray-600">Status</th>
                  <th className="text-left px-4 py-2.5 font-medium text-gray-600">Created</th>
                  <th className="text-right px-4 py-2.5 font-medium text-gray-600">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {periods.map((p) => (
                  <tr key={p.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-medium">
                      {new Date(p.year, p.month - 1).toLocaleString('en-GB', { month: 'long', year: 'numeric' })}
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={p.status as PeriodStatus} /></td>
                    <td className="px-4 py-3 text-gray-500">{new Date(p.created_at).toLocaleDateString('en-GB')}</td>
                    <td className="px-4 py-3 text-right">
                      <Link to={`/payroll/${p.id}`} className="text-brand-600 hover:underline text-sm">Open</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )
}
