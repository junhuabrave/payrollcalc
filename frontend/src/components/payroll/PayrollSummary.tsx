import type { PayrollRecord } from '../../types'

function sum(records: PayrollRecord[], field: keyof PayrollRecord): number {
  return records.reduce((acc, r) => acc + Number(r[field] || 0), 0)
}

function fmt(n: number) {
  return `£${n.toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export default function PayrollSummary({ records }: { records: PayrollRecord[] }) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 mb-4">
      {[
        { label: 'Gross Pay', value: fmt(sum(records, 'gross_pay')) },
        { label: 'Base Pay', value: fmt(sum(records, 'base_pay')) },
        { label: 'Overtime', value: fmt(sum(records, 'overtime_pay')) },
        { label: 'Deductions', value: fmt(sum(records, 'underhours_deduction')) },
        { label: 'Advances', value: fmt(sum(records, 'advance_deduction')) },
        { label: 'Leave Settlement', value: fmt(sum(records, 'leave_settlement')) },
      ].map(({ label, value }) => (
        <div key={label} className="bg-white rounded-lg border border-gray-200 p-3">
          <p className="text-xs text-gray-500">{label}</p>
          <p className="text-base font-bold text-gray-900 mt-0.5">{value}</p>
        </div>
      ))}
    </div>
  )
}
