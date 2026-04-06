import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Calculator, Upload, Download, Lock, Send, CheckCheck, RotateCcw, Info } from 'lucide-react'
import PageHeader from '../components/layout/PageHeader'
import StatusBadge from '../components/shared/StatusBadge'
import PayrollTable from '../components/payroll/PayrollTable'
import PayrollSummary from '../components/payroll/PayrollSummary'
import SpreadsheetUploader from '../components/upload/SpreadsheetUploader'
import { payrollApi } from '../api/payroll'
import { employeesApi } from '../api/employees'
import { companiesApi } from '../api/companies'
import type { PayrollRecord, PeriodStatus } from '../types'

const COMPANY_ID = 1

// ── Forward transitions ──────────────────────────────────────────────────────
const NEXT_STATUS: Partial<Record<PeriodStatus, PeriodStatus>> = {
  DRAFT: 'SUBMITTED',
  SUBMITTED: 'APPROVED',
  APPROVED: 'LOCKED',
}
const NEXT_LABEL: Partial<Record<PeriodStatus, string>> = {
  DRAFT: 'Submit for Review',
  SUBMITTED: 'Approve',
  APPROVED: 'Lock & Finalise',
}
const NEXT_ICON: Partial<Record<PeriodStatus, React.ReactNode>> = {
  DRAFT: <Send size={14} />,
  SUBMITTED: <CheckCheck size={14} />,
  APPROVED: <Lock size={14} />,
}

// ── Backward transitions ─────────────────────────────────────────────────────
const PREV_STATUS: Partial<Record<PeriodStatus, PeriodStatus>> = {
  SUBMITTED: 'DRAFT',
  APPROVED: 'SUBMITTED',
}
const PREV_LABEL: Partial<Record<PeriodStatus, string>> = {
  SUBMITTED: 'Revert to Draft',
  APPROVED: 'Unapprove',
}

// ── Status definitions (shown in the info bar) ───────────────────────────────
const STATUS_DEFINITION: Record<PeriodStatus, string> = {
  DRAFT: 'Being prepared — hours can be entered, calculations run, and records edited freely.',
  SUBMITTED: 'Submitted for review — data is frozen pending approval. Revert to Draft to make further changes.',
  APPROVED: 'Signed off and ready to pay out. Lock to finalise permanently, or Unapprove to send back for changes.',
  LOCKED: 'Finalised and paid — this period is permanently closed. No further changes are possible.',
}

export default function PayrollRun() {
  const { periodId } = useParams<{ periodId: string }>()
  const pid = Number(periodId)
  const qc = useQueryClient()
  const [showUpload, setShowUpload] = useState(false)
  const [error, setError] = useState('')

  const { data: period, isLoading: periodLoading } = useQuery({ queryKey: ['period', pid], queryFn: () => payrollApi.getPeriod(pid) })
  const { data: records = [], isLoading: recordsLoading } = useQuery({ queryKey: ['records', pid], queryFn: () => payrollApi.listRecords(pid) })
  const { data: employees = [] } = useQuery({ queryKey: ['employees', COMPANY_ID], queryFn: () => employeesApi.list(COMPANY_ID, { active_only: false }) })
  const { data: shops = [] } = useQuery({ queryKey: ['shops', COMPANY_ID], queryFn: () => companiesApi.listShops(COMPANY_ID) })

  const calculate = useMutation({
    mutationFn: () => payrollApi.calculate(pid),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['records', pid] }),
    onError: (e: Error) => setError(e.message),
  })

  const transition = useMutation({
    mutationFn: (status: PeriodStatus) => payrollApi.updateStatus(pid, status),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['period', pid] }); setError('') },
    onError: (e: Error) => setError(e.message),
  })

  const override = useMutation({
    mutationFn: ({ empId, data }: { empId: number; data: Partial<PayrollRecord> }) =>
      payrollApi.overrideRecord(pid, empId, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['records', pid] }),
  })

  const handleUpdateHours = (employeeId: number, hours: string, revenue: string) => {
    const data: Partial<PayrollRecord> = { hours_worked: hours || undefined }
    if (revenue) data.shop_revenue = revenue
    override.mutate({ empId: employeeId, data })
  }

  if (periodLoading || !period) return <div className="p-8 text-sm text-gray-500">Loading…</div>

  const status = period.status as PeriodStatus
  const isLocked = status === 'LOCKED'
  const nextStatus = NEXT_STATUS[status]
  const prevStatus = PREV_STATUS[status]
  const monthName = new Date(period.year, period.month - 1).toLocaleString('en-GB', { month: 'long', year: 'numeric' })

  return (
    <div>
      <PageHeader
        title={monthName}
        subtitle={`Payroll Run · Period #${pid}`}
        actions={
          <div className="flex items-center gap-2">
            <StatusBadge status={status} />

            {/* ── Edit-mode actions (not locked) ───────────────── */}
            {!isLocked && (
              <>
                <button
                  onClick={() => calculate.mutate()}
                  disabled={calculate.isPending}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50"
                >
                  <Calculator size={14} /> {calculate.isPending ? 'Calculating…' : 'Calculate All'}
                </button>
                <button
                  onClick={() => setShowUpload(!showUpload)}
                  className="flex items-center gap-1.5 px-3 py-1.5 text-sm border border-gray-300 rounded-md hover:bg-gray-50"
                >
                  <Upload size={14} /> Upload
                </button>
              </>
            )}

            {/* ── Export (always available) ─────────────────────── */}
            <a
              href={payrollApi.exportUrl(pid)}
              download
              className="flex items-center gap-1.5 px-3 py-1.5 text-sm border border-gray-300 rounded-md hover:bg-gray-50"
            >
              <Download size={14} /> Export
            </a>

            {/* ── Backward transition (Revert / Unapprove) ─────── */}
            {prevStatus && (
              <button
                onClick={() => transition.mutate(prevStatus)}
                disabled={transition.isPending}
                title={PREV_LABEL[status]}
                className="flex items-center gap-1.5 px-3 py-1.5 text-sm border border-amber-300 text-amber-700 rounded-md hover:bg-amber-50 disabled:opacity-50"
              >
                <RotateCcw size={14} /> {PREV_LABEL[status]}
              </button>
            )}

            {/* ── Forward transition (Submit / Approve / Lock) ──── */}
            {nextStatus && (
              <button
                onClick={() => transition.mutate(nextStatus)}
                disabled={transition.isPending}
                className="flex items-center gap-1.5 px-3 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700 disabled:opacity-50"
              >
                {NEXT_ICON[status]} {NEXT_LABEL[status]}
              </button>
            )}
          </div>
        }
      />

      {/* ── Status definition bar ────────────────────────────────────────── */}
      <div className={`px-6 py-2 flex items-start gap-2 text-xs border-b ${
        status === 'DRAFT'      ? 'bg-gray-50 border-gray-200 text-gray-600' :
        status === 'SUBMITTED'  ? 'bg-blue-50 border-blue-100 text-blue-700' :
        status === 'APPROVED'   ? 'bg-green-50 border-green-100 text-green-700' :
                                  'bg-purple-50 border-purple-100 text-purple-700'
      }`}>
        <Info size={13} className="mt-0.5 shrink-0" />
        <span><strong>{status}:</strong> {STATUS_DEFINITION[status]}</span>
      </div>

      <div className="p-6 space-y-4">
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 text-sm px-4 py-2 rounded-md">
            {error}
          </div>
        )}

        {showUpload && !isLocked && (
          <div className="bg-white rounded-lg border border-gray-200 p-4">
            <h3 className="text-sm font-semibold text-gray-900 mb-3">Upload Spreadsheet</h3>
            <SpreadsheetUploader
              periodId={pid}
              onCommit={() => { setShowUpload(false); qc.invalidateQueries({ queryKey: ['records', pid] }) }}
            />
          </div>
        )}

        {records.length > 0 && <PayrollSummary records={records} />}

        {recordsLoading ? (
          <div className="p-8 text-center text-sm text-gray-500">Loading records…</div>
        ) : records.length === 0 ? (
          <div className="bg-white rounded-lg border border-gray-200 p-8 text-center">
            <p className="text-sm text-gray-500 mb-3">No records yet. Click <strong>Calculate All</strong> to generate payroll records for all active employees, or upload a spreadsheet with hours.</p>
            <button
              onClick={() => calculate.mutate()}
              disabled={calculate.isPending}
              className="flex items-center gap-1.5 px-4 py-2 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700 mx-auto disabled:opacity-50"
            >
              <Calculator size={14} /> {calculate.isPending ? 'Calculating…' : 'Calculate All'}
            </button>
          </div>
        ) : (
          <PayrollTable
            records={records}
            employees={employees}
            shops={shops}
            status={status}
            onUpdateHours={handleUpdateHours}
            onOverride={(empId, data) => override.mutate({ empId, data })}
          />
        )}
      </div>
    </div>
  )
}
