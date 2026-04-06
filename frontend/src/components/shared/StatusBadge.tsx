import clsx from 'clsx'
import type { PeriodStatus } from '../../types'

const styles: Record<PeriodStatus, string> = {
  DRAFT: 'bg-gray-100 text-gray-700',
  SUBMITTED: 'bg-yellow-100 text-yellow-800',
  APPROVED: 'bg-blue-100 text-blue-800',
  LOCKED: 'bg-green-100 text-green-800',
}

export default function StatusBadge({ status }: { status: PeriodStatus }) {
  return (
    <span className={clsx('inline-flex items-center px-2 py-0.5 rounded text-xs font-medium', styles[status])}>
      {status}
    </span>
  )
}
