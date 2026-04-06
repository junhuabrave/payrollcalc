import { useForm } from 'react-hook-form'
import type { Employee, EmployeeType, Shop } from '../../types'

interface FormData {
  first_name: string
  last_name: string
  employee_code: string
  employee_type: EmployeeType
  shop_id: string
  monthly_salary: string
  hourly_rate: string
  start_date: string
  annual_leave_days: string
}

interface Props {
  shops: Shop[]
  onSubmit: (data: Partial<Employee>) => Promise<void>
  onClose: () => void
  initial?: Partial<Employee>
  isEdit?: boolean
}

export default function EmployeeForm({ shops, onSubmit, onClose, initial, isEdit }: Props) {
  const { register, handleSubmit, watch, formState: { errors, isSubmitting } } = useForm<FormData>({
    defaultValues: {
      first_name: initial?.first_name || '',
      last_name: initial?.last_name || '',
      employee_code: initial?.employee_code || '',
      employee_type: initial?.employee_type || 'FULL_TIME',
      shop_id: initial?.shop_id?.toString() || '',
      monthly_salary: initial?.monthly_salary || '',
      hourly_rate: initial?.hourly_rate || '',
      start_date: initial?.start_date || '',
      annual_leave_days: initial?.annual_leave_days?.toString() || '28',
    },
  })

  const employeeType = watch('employee_type')

  const submit = handleSubmit(async (data) => {
    await onSubmit({
      ...data,
      shop_id: data.shop_id ? Number(data.shop_id) : undefined,
      annual_leave_days: Number(data.annual_leave_days),
      monthly_salary: (employeeType !== 'PART_TIME' && data.monthly_salary) ? data.monthly_salary : undefined,
      hourly_rate: (employeeType === 'PART_TIME' && data.hourly_rate) ? data.hourly_rate : undefined,
    })
  })

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={onClose}>
      <div className="bg-white rounded-lg shadow-xl w-full max-w-lg p-6" onClick={(e) => e.stopPropagation()}>
        <h2 className="text-base font-semibold text-gray-900 mb-4">{isEdit ? 'Edit Employee' : 'Onboard Employee'}</h2>
        <form onSubmit={submit} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">First Name</label>
              <input {...register('first_name', { required: true })} className="input-field" />
              {errors.first_name && <p className="text-xs text-red-600 mt-0.5">Required</p>}
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Last Name</label>
              <input {...register('last_name', { required: true })} className="input-field" />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Employee Code</label>
              <input {...register('employee_code', { required: true })} className="input-field" placeholder="EMP001" />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Type</label>
              <select {...register('employee_type')} className="input-field">
                <option value="FULL_TIME">Full Time</option>
                <option value="PART_TIME">Part Time</option>
                <option value="MANAGER">Manager</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Shop</label>
              <select {...register('shop_id')} className="input-field">
                <option value="">— None —</option>
                {shops.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Start Date</label>
              <input type="date" {...register('start_date', { required: true })} className="input-field" />
            </div>
          </div>

          {employeeType !== 'PART_TIME' && (
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Monthly Salary (£)</label>
              <input type="number" step="0.01" {...register('monthly_salary', { required: employeeType !== 'PART_TIME' })} className="input-field" placeholder="3000.00" />
              {errors.monthly_salary && <p className="text-xs text-red-600 mt-0.5">Required for this employee type</p>}
            </div>
          )}

          {employeeType === 'PART_TIME' && (
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">Hourly Rate (£) — leave blank to use minimum wage</label>
              <input type="number" step="0.01" {...register('hourly_rate')} className="input-field" placeholder="12.21" />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-gray-700 mb-1">Annual Leave Days</label>
            <input type="number" {...register('annual_leave_days')} className="input-field" />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="px-3 py-1.5 text-sm border border-gray-300 rounded-md hover:bg-gray-50">Cancel</button>
            <button type="submit" disabled={isSubmitting} className="px-4 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700 disabled:opacity-50">
              {isSubmitting ? 'Saving…' : (isEdit ? 'Update' : 'Onboard')}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
