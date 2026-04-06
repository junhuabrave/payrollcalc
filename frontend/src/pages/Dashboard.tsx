import { useQuery } from '@tanstack/react-query'
import { Users, Store, CalendarDays, AlertCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
import PageHeader from '../components/layout/PageHeader'
import { companiesApi } from '../api/companies'
import { employeesApi } from '../api/employees'
import { payrollApi } from '../api/payroll'

const COMPANY_ID = 1

function StatCard({ label, value, icon: Icon, to }: { label: string; value: string | number; icon: React.ElementType; to: string }) {
  return (
    <Link to={to} className="bg-white rounded-lg border border-gray-200 p-5 hover:border-brand-500 transition-colors">
      <div className="flex items-center justify-between">
        <span className="text-sm text-gray-500">{label}</span>
        <Icon size={18} className="text-brand-600" />
      </div>
      <div className="mt-2 text-2xl font-bold text-gray-900">{value}</div>
    </Link>
  )
}

export default function Dashboard() {
  const { data: shops = [] } = useQuery({ queryKey: ['shops', COMPANY_ID], queryFn: () => companiesApi.listShops(COMPANY_ID) })
  const { data: employees = [] } = useQuery({ queryKey: ['employees', COMPANY_ID], queryFn: () => employeesApi.list(COMPANY_ID) })
  const { data: periods = [] } = useQuery({ queryKey: ['periods', COMPANY_ID], queryFn: () => payrollApi.listPeriods(COMPANY_ID) })

  const pendingPeriods = periods.filter((p) => p.status === 'DRAFT' || p.status === 'SUBMITTED')
  const totalGross = 0 // would sum from latest locked period

  return (
    <div>
      <PageHeader title="Dashboard" subtitle="Overview of your payroll system" />
      <div className="p-6 space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard label="Active Employees" value={employees.length} icon={Users} to="/employees" />
          <StatCard label="Shops" value={shops.filter((s) => s.is_active).length} icon={Store} to="/shops" />
          <StatCard label="Payroll Periods" value={periods.length} icon={CalendarDays} to="/payroll" />
          <StatCard label="Pending Review" value={pendingPeriods.length} icon={AlertCircle} to="/payroll" />
        </div>

        {pendingPeriods.length > 0 && (
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
            <h3 className="text-sm font-medium text-yellow-800 mb-2">Pending payroll periods</h3>
            <ul className="space-y-1">
              {pendingPeriods.map((p) => (
                <li key={p.id}>
                  <Link to={`/payroll/${p.id}`} className="text-sm text-yellow-700 hover:underline">
                    {new Date(p.year, p.month - 1).toLocaleString('en-GB', { month: 'long', year: 'numeric' })} — {p.status}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="bg-white rounded-lg border border-gray-200 p-5">
          <h3 className="text-sm font-semibold text-gray-900 mb-3">Recent Payroll Periods</h3>
          {periods.length === 0 ? (
            <p className="text-sm text-gray-500">No payroll periods yet. <Link to="/payroll" className="text-brand-600 hover:underline">Create one</Link>.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100">
                  <th className="text-left py-1.5 font-medium text-gray-600">Period</th>
                  <th className="text-left py-1.5 font-medium text-gray-600">Status</th>
                  <th className="text-right py-1.5 font-medium text-gray-600">Action</th>
                </tr>
              </thead>
              <tbody>
                {periods.slice(0, 5).map((p) => (
                  <tr key={p.id} className="border-b border-gray-50 hover:bg-gray-50">
                    <td className="py-2">
                      {new Date(p.year, p.month - 1).toLocaleString('en-GB', { month: 'long', year: 'numeric' })}
                    </td>
                    <td className="py-2">
                      <span className={`inline-flex px-2 py-0.5 rounded text-xs font-medium ${
                        p.status === 'LOCKED' ? 'bg-green-100 text-green-800' :
                        p.status === 'APPROVED' ? 'bg-blue-100 text-blue-800' :
                        p.status === 'SUBMITTED' ? 'bg-yellow-100 text-yellow-800' :
                        'bg-gray-100 text-gray-700'
                      }`}>{p.status}</span>
                    </td>
                    <td className="py-2 text-right">
                      <Link to={`/payroll/${p.id}`} className="text-brand-600 hover:underline text-xs">View</Link>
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
