import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import PageHeader from '../components/layout/PageHeader'
import { employeesApi } from '../api/employees'
import { leaveApi } from '../api/leave'

const COMPANY_ID = 1

export default function AnnualLeave() {
  const { data: employees = [] } = useQuery({
    queryKey: ['employees', COMPANY_ID],
    queryFn: () => employeesApi.list(COMPANY_ID, { employee_type: undefined }),
  })

  const ftEmployees = employees.filter((e) => e.employee_type !== 'PART_TIME')

  return (
    <div>
      <PageHeader title="Annual Leave" subtitle="Leave balances across all employees" />
      <div className="p-6">
        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                <th className="text-left px-4 py-2.5 font-medium text-gray-600">Employee</th>
                <th className="text-left px-4 py-2.5 font-medium text-gray-600">Type</th>
                <th className="text-left px-4 py-2.5 font-medium text-gray-600">Start Date</th>
                <th className="text-right px-4 py-2.5 font-medium text-gray-600">Entitlement</th>
                <th className="text-right px-4 py-2.5 font-medium text-gray-600"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {ftEmployees.map((emp) => (
                <tr key={emp.id} className="hover:bg-gray-50">
                  <td className="px-4 py-2.5">
                    <Link to={`/employees/${emp.id}`} className="font-medium text-brand-600 hover:underline">
                      {emp.first_name} {emp.last_name}
                    </Link>
                  </td>
                  <td className="px-4 py-2.5 text-gray-500">{emp.employee_type.replace('_', ' ')}</td>
                  <td className="px-4 py-2.5 text-gray-500">{emp.start_date}</td>
                  <td className="px-4 py-2.5 text-right">{emp.annual_leave_days} days</td>
                  <td className="px-4 py-2.5 text-right">
                    <Link to={`/employees/${emp.id}`} className="text-xs text-brand-600 hover:underline">View leave →</Link>
                  </td>
                </tr>
              ))}
              {ftEmployees.length === 0 && (
                <tr><td colSpan={5} className="px-4 py-8 text-center text-gray-500">No full-time employees found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
