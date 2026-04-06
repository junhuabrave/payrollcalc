export type EmployeeType = 'FULL_TIME' | 'PART_TIME' | 'MANAGER'
export type PeriodStatus = 'DRAFT' | 'SUBMITTED' | 'APPROVED' | 'LOCKED'

export interface Company {
  id: number
  name: string
  country: string
  created_at: string
}

export interface Shop {
  id: number
  company_id: number
  name: string
  location: string | null
  is_active: boolean
}

export interface Employee {
  id: number
  company_id: number
  shop_id: number | null
  first_name: string
  last_name: string
  employee_code: string
  employee_type: EmployeeType
  monthly_salary: string | null
  hourly_rate: string | null
  start_date: string
  end_date: string | null
  is_active: boolean
  annual_leave_days: number
  created_at: string
  updated_at: string
}

export interface PayrollPeriod {
  id: number
  company_id: number
  year: number
  month: number
  status: PeriodStatus
  created_at: string
  updated_at: string
}

export interface PayrollRecord {
  id: number
  payroll_period_id: number
  employee_id: number
  shop_id: number | null
  employee_type_snapshot: string | null
  hours_worked: string | null
  shop_revenue: string | null
  base_pay: string | null
  overtime_hours: string
  overtime_pay: string
  underhours_deduction: string
  revenue_bonus: string
  advance_deduction: string
  leave_settlement: string
  is_final_month: boolean
  gross_pay: string | null
  is_manually_edited: boolean
  notes: string | null
  calculated_at: string | null
  created_at: string
  updated_at: string
}

export interface LeaveBalance {
  id: number
  employee_id: number
  leave_year_start: string
  total_days: number
  days_taken: string
  days_settled: string
  days_remaining: string | null
}

export interface LeaveTransaction {
  id: number
  employee_id: number
  balance_id: number | null
  payroll_record_id: number | null
  transaction_date: string
  days_delta: string
  transaction_type: string
  notes: string | null
  created_at: string
}

export interface PayAdvance {
  id: number
  employee_id: number
  advance_date: string
  amount: string
  amount_repaid: string
  is_fully_repaid: boolean
  notes: string | null
  created_at: string
}

export interface MinWageRate {
  id: number
  company_id: number | null
  rate: string
  effective_from: string
  effective_to: string | null
  created_at: string
}

export interface BonusThreshold {
  id: number
  company_id: number
  shop_id: number | null
  revenue_threshold: string
  bonus_amount: string
  is_active: boolean
}

export interface UploadRowPreview {
  row_number: number
  employee_code: string
  employee_id: number | null
  employee_name: string | null
  hours_worked: string | null
  shop_revenue: string | null
  errors: string[]
  warnings: string[]
}

export interface UploadPreviewResponse {
  total_rows: number
  valid_rows: number
  error_rows: number
  rows: UploadRowPreview[]
}
