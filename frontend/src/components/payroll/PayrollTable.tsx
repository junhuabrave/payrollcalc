import { useState } from 'react'
import type { Employee, PayrollRecord, PeriodStatus, Shop } from '../../types'
import { Pencil, Check, X, ChevronDown, ChevronRight } from 'lucide-react'

function fmtMoney(v: string | number | null | undefined) {
  if (v == null || v === '') return '—'
  return `£${Number(v).toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

function fmtZero(v: string | number | null | undefined) {
  if (v == null || v === '' || Number(v) === 0) return '—'
  return fmtMoney(v)
}

function fmtNeg(v: string | number | null | undefined) {
  if (v == null || v === '' || Number(v) === 0) return '—'
  return <span className="text-red-600">-{fmtMoney(v)}</span>
}

interface Props {
  records: PayrollRecord[]
  employees: Employee[]
  shops: Shop[]
  status: PeriodStatus
  onUpdateHours: (employeeId: number, hours: string, revenue: string) => void
  onOverride: (employeeId: number, data: Partial<PayrollRecord>) => void
}

interface EditState {
  hours: string
  revenue: string
}

function sumField(recs: PayrollRecord[], field: keyof PayrollRecord): number {
  return recs.reduce((acc, r) => acc + Number(r[field] ?? 0), 0)
}

export default function PayrollTable({ records, employees, shops, status, onUpdateHours, onOverride }: Props) {
  const [editing, setEditing] = useState<number | null>(null)   // employee_id being edited
  const [editState, setEditState] = useState<EditState>({ hours: '', revenue: '' })
  const [collapsed, setCollapsed] = useState<Set<number | null>>(new Set())

  const empMap = Object.fromEntries(employees.map((e) => [e.id, e]))
  const shopMap = Object.fromEntries(shops.map((s) => [s.id, s]))
  const isLocked = status === 'LOCKED'

  const startEdit = (rec: PayrollRecord) => {
    setEditing(rec.employee_id)
    setEditState({ hours: rec.hours_worked ?? '', revenue: rec.shop_revenue ?? '' })
  }
  const confirmEdit = (employeeId: number) => {
    onUpdateHours(employeeId, editState.hours, editState.revenue)
    setEditing(null)
  }
  const toggleCollapse = (shopId: number | null) => {
    setCollapsed((prev) => {
      const next = new Set(prev)
      next.has(shopId) ? next.delete(shopId) : next.add(shopId)
      return next
    })
  }

  // ── Group records by shop ────────────────────────────────────────────────
  const shopOrder: (number | null)[] = [
    ...shops.map((s) => s.id),
    null, // "Unassigned" at the end
  ]
  const grouped = new Map<number | null, PayrollRecord[]>()
  for (const sid of shopOrder) grouped.set(sid, [])
  for (const rec of records) {
    const sid = rec.shop_id ?? null
    if (!grouped.has(sid)) grouped.set(sid, [])
    grouped.get(sid)!.push(rec)
  }
  // Remove groups with no records
  const activeGroups = shopOrder.filter((sid) => (grouped.get(sid)?.length ?? 0) > 0)

  return (
    <div className="space-y-3">
      {activeGroups.map((shopId) => {
        const groupRecords = grouped.get(shopId)!
        const shop = shopId != null ? shopMap[shopId] : null
        const shopName = shop?.name ?? 'Unassigned'
        const isOpen = !collapsed.has(shopId)
        const totalGross = sumField(groupRecords, 'gross_pay')
        const totalHours = sumField(groupRecords, 'hours_worked')

        return (
          <div key={shopId ?? 'unassigned'} className="bg-white rounded-lg border border-gray-200 overflow-hidden">

            {/* ── Shop header ─────────────────────────────────────────────── */}
            <button
              onClick={() => toggleCollapse(shopId)}
              className="w-full flex items-center justify-between px-4 py-3 bg-gray-50 border-b border-gray-200 hover:bg-gray-100 transition-colors"
            >
              <div className="flex items-center gap-2">
                {isOpen ? <ChevronDown size={15} className="text-gray-500" /> : <ChevronRight size={15} className="text-gray-500" />}
                <span className="font-semibold text-gray-900 text-sm">{shopName}</span>
                <span className="text-xs text-gray-400">{groupRecords.length} employee{groupRecords.length !== 1 ? 's' : ''}</span>
              </div>
              <div className="flex items-center gap-6 text-xs text-gray-500">
                <span>{totalHours.toFixed(2)} hrs</span>
                <span className="font-semibold text-gray-900">{fmtMoney(totalGross)}</span>
              </div>
            </button>

            {/* ── Employees table ──────────────────────────────────────────── */}
            {isOpen && (
              <div className="overflow-x-auto">
                <table className="w-full text-sm min-w-[900px]">
                  <thead className="bg-gray-50 border-b border-gray-200">
                    <tr>
                      <th className="text-left px-3 py-2 font-medium text-gray-500 text-xs">Employee</th>
                      <th className="text-left px-3 py-2 font-medium text-gray-500 text-xs">Type</th>
                      <th className="text-right px-3 py-2 font-medium text-gray-500 text-xs">Days / Hrs</th>
                      <th className="text-right px-3 py-2 font-medium text-gray-500 text-xs">Shop Revenue</th>
                      <th className="text-right px-3 py-2 font-medium text-gray-500 text-xs">Base Pay</th>
                      <th className="text-right px-3 py-2 font-medium text-gray-500 text-xs">Overtime</th>
                      <th className="text-right px-3 py-2 font-medium text-gray-500 text-xs">Deduction</th>
                      <th className="text-right px-3 py-2 font-medium text-gray-500 text-xs">Bonus</th>
                      <th className="text-right px-3 py-2 font-medium text-gray-500 text-xs">Advance</th>
                      <th className="text-right px-3 py-2 font-medium text-gray-500 text-xs">Leave</th>
                      <th className="text-right px-3 py-2 font-medium text-gray-700 text-xs bg-gray-100">Gross Pay</th>
                      <th className="px-3 py-2 w-12"></th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {groupRecords.map((rec) => {
                      const emp = empMap[rec.employee_id]
                      const isEditing = editing === rec.employee_id
                      const empType = rec.employee_type_snapshot ?? emp?.employee_type ?? ''
                      const isManager = empType === 'MANAGER'
                      const isFullTime = empType === 'FULL_TIME'

                      return (
                        <tr
                          key={rec.id}
                          className={[
                            'hover:bg-gray-50',
                            rec.is_manually_edited && !rec.is_final_month ? 'bg-yellow-50' : '',
                            rec.is_final_month ? 'bg-red-50' : '',
                          ].join(' ')}
                        >
                          {/* Name */}
                          <td className="px-3 py-2">
                            <div className="font-medium text-gray-900">
                              {emp ? `${emp.first_name} ${emp.last_name}` : `#${rec.employee_id}`}
                            </div>
                            <div className="flex gap-2 mt-0.5">
                              {rec.is_final_month && <span className="text-xs text-red-500 font-medium">Final month</span>}
                              {rec.is_manually_edited && <span className="text-xs text-yellow-600 font-medium">Edited</span>}
                            </div>
                          </td>

                          {/* Type */}
                          <td className="px-3 py-2 text-gray-500 text-xs">
                            {empType.replace('_', ' ')}
                          </td>

                          {/* Days (FT/Manager) or Hours (PT) — editable */}
                          <td className="px-3 py-2 text-right">
                            {isEditing && !isLocked ? (
                              <input
                                type="number"
                                step={isManager || isFullTime ? '0.5' : '0.25'}
                                min="0"
                                value={editState.hours}
                                onChange={(e) => setEditState((s) => ({ ...s, hours: e.target.value }))}
                                className="w-20 text-right border border-brand-300 rounded px-1.5 py-0.5 text-sm"
                                autoFocus
                              />
                            ) : (
                              <span>
                                {rec.hours_worked
                                  ? `${Number(rec.hours_worked).toFixed(isManager || isFullTime ? 1 : 2)}${isManager || isFullTime ? 'd' : 'h'}`
                                  : '—'}
                              </span>
                            )}
                          </td>

                          {/* Shop revenue — editable for managers */}
                          <td className="px-3 py-2 text-right">
                            {isEditing && !isLocked && isManager ? (
                              <input
                                type="number" step="0.01" min="0"
                                value={editState.revenue}
                                onChange={(e) => setEditState((s) => ({ ...s, revenue: e.target.value }))}
                                className="w-28 text-right border border-brand-300 rounded px-1.5 py-0.5 text-sm"
                                placeholder="0.00"
                              />
                            ) : (
                              <span className="text-gray-600">
                                {rec.shop_revenue
                                  ? `£${Number(rec.shop_revenue).toLocaleString('en-GB', { maximumFractionDigits: 0 })}`
                                  : isManager ? <span className="text-amber-500 text-xs">missing</span> : '—'
                                }
                              </span>
                            )}
                          </td>

                          {/* Calculated columns */}
                          <td className="px-3 py-2 text-right text-gray-700">{fmtMoney(rec.base_pay)}</td>
                          <td className="px-3 py-2 text-right text-green-700">{fmtZero(rec.overtime_pay)}</td>
                          <td className="px-3 py-2 text-right">{fmtNeg(rec.underhours_deduction)}</td>
                          <td className="px-3 py-2 text-right text-green-700">{fmtZero(rec.revenue_bonus)}</td>
                          <td className="px-3 py-2 text-right">{fmtNeg(rec.advance_deduction)}</td>
                          <td className="px-3 py-2 text-right text-gray-600">{fmtZero(rec.leave_settlement)}</td>

                          {/* Gross */}
                          <td className="px-3 py-2 text-right font-bold bg-gray-50">{fmtMoney(rec.gross_pay)}</td>

                          {/* Edit controls */}
                          <td className="px-3 py-2">
                            {!isLocked && (
                              <div className="flex items-center gap-1 justify-center">
                                {isEditing ? (
                                  <>
                                    <button onClick={() => confirmEdit(rec.employee_id)} className="text-green-600 hover:text-green-800"><Check size={14} /></button>
                                    <button onClick={() => setEditing(null)} className="text-gray-400 hover:text-gray-600"><X size={14} /></button>
                                  </>
                                ) : (
                                  <button onClick={() => startEdit(rec)} className="text-gray-300 hover:text-brand-600"><Pencil size={14} /></button>
                                )}
                              </div>
                            )}
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>

                  {/* ── Shop subtotals ─────────────────────────────────────── */}
                  <tfoot className="border-t-2 border-gray-200 bg-gray-50">
                    <tr className="text-xs font-semibold text-gray-600">
                      <td className="px-3 py-2" colSpan={2}>Subtotal — {shopName}</td>
                      <td className="px-3 py-2 text-right">{sumField(groupRecords, 'hours_worked').toFixed(2)}</td>
                      <td className="px-3 py-2"></td>
                      <td className="px-3 py-2 text-right">{fmtMoney(sumField(groupRecords, 'base_pay'))}</td>
                      <td className="px-3 py-2 text-right text-green-700">{fmtMoney(sumField(groupRecords, 'overtime_pay'))}</td>
                      <td className="px-3 py-2 text-right text-red-600">
                        {sumField(groupRecords, 'underhours_deduction') > 0
                          ? `-${fmtMoney(sumField(groupRecords, 'underhours_deduction'))}`
                          : '—'}
                      </td>
                      <td className="px-3 py-2 text-right text-green-700">{fmtMoney(sumField(groupRecords, 'revenue_bonus'))}</td>
                      <td className="px-3 py-2 text-right text-red-600">
                        {sumField(groupRecords, 'advance_deduction') > 0
                          ? `-${fmtMoney(sumField(groupRecords, 'advance_deduction'))}`
                          : '—'}
                      </td>
                      <td className="px-3 py-2 text-right">{fmtMoney(sumField(groupRecords, 'leave_settlement'))}</td>
                      <td className="px-3 py-2 text-right font-bold text-gray-900 bg-gray-100">{fmtMoney(totalGross)}</td>
                      <td></td>
                    </tr>
                  </tfoot>
                </table>
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
