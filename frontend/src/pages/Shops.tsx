import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus } from 'lucide-react'
import PageHeader from '../components/layout/PageHeader'
import { companiesApi } from '../api/companies'
import { employeesApi } from '../api/employees'
import { configApi } from '../api/config'

const COMPANY_ID = 1

export default function Shops() {
  const qc = useQueryClient()
  const [showAdd, setShowAdd] = useState(false)
  const [newName, setNewName] = useState('')
  const [newLocation, setNewLocation] = useState('')

  const { data: shops = [] } = useQuery({ queryKey: ['shops', COMPANY_ID], queryFn: () => companiesApi.listShops(COMPANY_ID) })
  const { data: employees = [] } = useQuery({ queryKey: ['employees', COMPANY_ID], queryFn: () => employeesApi.list(COMPANY_ID) })
  const { data: thresholds = [] } = useQuery({ queryKey: ['thresholds', COMPANY_ID], queryFn: () => configApi.listBonusThresholds(COMPANY_ID) })

  const createShop = useMutation({
    mutationFn: () => companiesApi.createShop(COMPANY_ID, { name: newName, location: newLocation }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['shops'] }); setShowAdd(false); setNewName(''); setNewLocation('') },
  })

  const empCountByShop = employees.reduce<Record<number, number>>((acc, e) => {
    if (e.shop_id) acc[e.shop_id] = (acc[e.shop_id] || 0) + 1
    return acc
  }, {})

  const thresholdsByShop = thresholds.reduce<Record<string, typeof thresholds>>((acc, t) => {
    const key = t.shop_id?.toString() || 'global'
    acc[key] = [...(acc[key] || []), t]
    return acc
  }, {})

  return (
    <div>
      <PageHeader
        title="Shops"
        subtitle="Manage shop locations"
        actions={
          <button onClick={() => setShowAdd(true)} className="flex items-center gap-1.5 px-3 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700">
            <Plus size={15} /> Add Shop
          </button>
        }
      />
      <div className="p-6 space-y-4">
        {showAdd && (
          <div className="bg-white rounded-lg border border-gray-200 p-4 flex items-center gap-3">
            <input value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="Shop name" className="input-field flex-1" />
            <input value={newLocation} onChange={(e) => setNewLocation(e.target.value)} placeholder="Location" className="input-field flex-1" />
            <button onClick={() => createShop.mutate()} disabled={!newName} className="px-3 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700 disabled:opacity-50">Add</button>
            <button onClick={() => setShowAdd(false)} className="text-sm text-gray-500">Cancel</button>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {shops.map((shop) => {
            const shopThresholds = thresholdsByShop[shop.id.toString()] || []
            return (
              <div key={shop.id} className="bg-white rounded-lg border border-gray-200 p-4">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="font-medium text-gray-900">{shop.name}</h3>
                  <span className={`text-xs px-2 py-0.5 rounded ${shop.is_active ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-500'}`}>
                    {shop.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
                <p className="text-sm text-gray-500 mb-3">{shop.location || '—'}</p>
                <div className="text-sm text-gray-600">{empCountByShop[shop.id] || 0} employees</div>
                {shopThresholds.length > 0 && (
                  <div className="mt-2 border-t border-gray-100 pt-2">
                    <p className="text-xs font-medium text-gray-500 mb-1">Manager Bonus Tiers</p>
                    {shopThresholds.map((t) => (
                      <div key={t.id} className="text-xs text-gray-600">
                        Revenue &gt; £{Number(t.revenue_threshold).toLocaleString('en-GB')} → £{Number(t.bonus_amount).toLocaleString('en-GB')}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
