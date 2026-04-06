import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2 } from 'lucide-react'
import PageHeader from '../components/layout/PageHeader'
import { configApi } from '../api/config'
import { companiesApi } from '../api/companies'

const COMPANY_ID = 1

export default function Settings() {
  const qc = useQueryClient()
  const [newRate, setNewRate] = useState('')
  const [newFrom, setNewFrom] = useState('')
  const [newBonusShop, setNewBonusShop] = useState<string>('')   // '' = all shops
  const [newThreshold, setNewThreshold] = useState('')
  const [newBonus, setNewBonus] = useState('')

  const { data: shops = [] } = useQuery({ queryKey: ['shops', COMPANY_ID], queryFn: () => companiesApi.listShops(COMPANY_ID) })
  const { data: minWages = [] } = useQuery({ queryKey: ['min-wages', COMPANY_ID], queryFn: () => configApi.listMinWages(COMPANY_ID) })
  const { data: thresholds = [] } = useQuery({ queryKey: ['thresholds', COMPANY_ID], queryFn: () => configApi.listBonusThresholds(COMPANY_ID) })

  const shopMap = Object.fromEntries(shops.map((s) => [s.id, s.name]))

  const addWage = useMutation({
    mutationFn: () => configApi.createMinWage(COMPANY_ID, { rate: newRate, effective_from: newFrom }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['min-wages'] }); setNewRate(''); setNewFrom('') },
  })

  const addThreshold = useMutation({
    mutationFn: () => configApi.createBonusThreshold(COMPANY_ID, {
      shop_id: newBonusShop ? Number(newBonusShop) : undefined,
      revenue_threshold: newThreshold,
      bonus_amount: newBonus,
    }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['thresholds'] })
      setNewThreshold('')
      setNewBonus('')
      setNewBonusShop('')
    },
  })

  const deleteThreshold = useMutation({
    mutationFn: (id: number) => configApi.deleteBonusThreshold(COMPANY_ID, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['thresholds'] }),
  })

  return (
    <div>
      <PageHeader title="Settings" subtitle="Company-wide payroll configuration" />
      <div className="p-6 space-y-8 max-w-2xl">

        {/* ── Minimum Wage ─────────────────────────────────────────────── */}
        <section>
          <h2 className="text-sm font-semibold text-gray-900 mb-1">UK Minimum Wage History</h2>
          <p className="text-xs text-gray-500 mb-3">
            Add a new row each April when the rate changes. The payroll engine uses the most recent rate at or before the pay date.
          </p>
          <div className="bg-white rounded-lg border border-gray-200 overflow-hidden mb-3">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-2 font-medium text-gray-600">Rate (£/hr)</th>
                  <th className="text-left px-4 py-2 font-medium text-gray-600">Effective From</th>
                  <th className="text-left px-4 py-2 font-medium text-gray-600">Effective To</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {minWages.map((w) => (
                  <tr key={w.id}>
                    <td className="px-4 py-2 font-mono">£{Number(w.rate).toFixed(2)}</td>
                    <td className="px-4 py-2">{w.effective_from}</td>
                    <td className="px-4 py-2 text-gray-400">{w.effective_to || 'Current'}</td>
                  </tr>
                ))}
                {minWages.length === 0 && (
                  <tr><td colSpan={3} className="px-4 py-4 text-center text-gray-500">No rates configured.</td></tr>
                )}
              </tbody>
            </table>
          </div>
          <div className="flex items-center gap-2">
            <input type="number" step="0.01" value={newRate} onChange={(e) => setNewRate(e.target.value)} placeholder="Rate e.g. 12.21" className="input-field w-36" />
            <input type="date" value={newFrom} onChange={(e) => setNewFrom(e.target.value)} className="input-field w-40" />
            <button onClick={() => addWage.mutate()} disabled={!newRate || !newFrom || addWage.isPending}
              className="flex items-center gap-1 px-3 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700 disabled:opacity-50">
              <Plus size={13} /> Add
            </button>
          </div>
        </section>

        {/* ── Manager Bonus Thresholds ──────────────────────────────────── */}
        <section>
          <h2 className="text-sm font-semibold text-gray-900 mb-1">Manager Bonus Thresholds</h2>
          <p className="text-xs text-gray-500 mb-3">
            When a shop's monthly revenue exceeds a threshold, the manager earns the corresponding bonus.
            You can set thresholds per shop, or leave as <strong>All shops</strong> to apply company-wide.
            Multiple tiers per shop are supported — the highest matched tier is paid.
          </p>

          <div className="bg-white rounded-lg border border-gray-200 overflow-hidden mb-3">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-2 font-medium text-gray-600">Shop</th>
                  <th className="text-right px-4 py-2 font-medium text-gray-600">Revenue exceeds</th>
                  <th className="text-right px-4 py-2 font-medium text-gray-600">Manager bonus</th>
                  <th className="text-center px-4 py-2 font-medium text-gray-600">Active</th>
                  <th className="px-4 py-2 w-8"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {thresholds.length === 0 && (
                  <tr><td colSpan={5} className="px-4 py-4 text-center text-gray-500">No thresholds configured yet.</td></tr>
                )}
                {/* Group by shop for readability */}
                {[null, ...shops.map((s) => s.id)].map((shopId) => {
                  const rows = thresholds.filter((t) => (t.shop_id ?? null) === shopId)
                  if (rows.length === 0) return null
                  return rows.map((t, i) => (
                    <tr key={t.id} className={!t.is_active ? 'opacity-50' : ''}>
                      {i === 0 ? (
                        <td className="px-4 py-2 font-medium text-gray-700" rowSpan={rows.length}>
                          {shopId == null ? <span className="text-gray-400 text-xs italic">All shops</span> : shopMap[shopId] ?? `Shop #${shopId}`}
                        </td>
                      ) : null}
                      <td className="px-4 py-2 text-right font-mono text-gray-600">
                        £{Number(t.revenue_threshold).toLocaleString('en-GB')}
                      </td>
                      <td className="px-4 py-2 text-right font-mono text-green-700 font-medium">
                        £{Number(t.bonus_amount).toLocaleString('en-GB')}
                      </td>
                      <td className="px-4 py-2 text-center">
                        <span className={`text-xs px-1.5 py-0.5 rounded-full ${t.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                          {t.is_active ? 'Active' : 'Off'}
                        </span>
                      </td>
                      <td className="px-4 py-2 text-center">
                        <button onClick={() => deleteThreshold.mutate(t.id)} title="Remove threshold"
                          className="text-gray-300 hover:text-red-500 transition-colors">
                          <Trash2 size={13} />
                        </button>
                      </td>
                    </tr>
                  ))
                })}
              </tbody>
            </table>
          </div>

          {/* Add new threshold */}
          <div className="bg-gray-50 rounded-lg border border-gray-200 p-4">
            <p className="text-xs font-medium text-gray-700 mb-3">Add a threshold</p>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs text-gray-500 mb-1">Shop</label>
                <select
                  value={newBonusShop}
                  onChange={(e) => setNewBonusShop(e.target.value)}
                  className="input-field w-full"
                >
                  <option value="">All shops (company-wide)</option>
                  {shops.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
              </div>
              <div />
              <div>
                <label className="block text-xs text-gray-500 mb-1">Revenue threshold (£)</label>
                <input
                  type="number" step="0.01" min="0"
                  value={newThreshold}
                  onChange={(e) => setNewThreshold(e.target.value)}
                  placeholder="e.g. 50000"
                  className="input-field w-full"
                />
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-1">Bonus amount (£)</label>
                <input
                  type="number" step="0.01" min="0"
                  value={newBonus}
                  onChange={(e) => setNewBonus(e.target.value)}
                  placeholder="e.g. 500"
                  className="input-field w-full"
                />
              </div>
            </div>
            <div className="mt-3 flex items-center justify-between">
              <p className="text-xs text-gray-400">
                Bonus is paid when revenue is <strong>strictly greater than</strong> the threshold (not equal).
              </p>
              <button
                onClick={() => addThreshold.mutate()}
                disabled={!newThreshold || !newBonus || addThreshold.isPending}
                className="flex items-center gap-1.5 px-4 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700 disabled:opacity-50"
              >
                <Plus size={13} /> Add Threshold
              </button>
            </div>
          </div>
        </section>

        {/* ── Standard Hours ────────────────────────────────────────────── */}
        <section>
          <h2 className="text-sm font-semibold text-gray-900 mb-2">Standard Hours</h2>
          <div className="bg-gray-50 rounded-lg border border-gray-200 p-4 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-600">Standard monthly hours</span>
              <span className="font-mono font-medium">162.85 hrs</span>
            </div>
            <div className="flex justify-between mt-2">
              <span className="text-gray-600">Default annual leave</span>
              <span className="font-mono font-medium">28 days</span>
            </div>
          </div>
        </section>

      </div>
    </div>
  )
}
