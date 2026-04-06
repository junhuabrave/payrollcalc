import { useRef, useState } from 'react'
import { Upload, CheckCircle, XCircle, AlertTriangle, FileDown } from 'lucide-react'
import client from '../../api/client'
import type { UploadPreviewResponse } from '../../types'

interface Props {
  periodId: number
  onCommit: () => void
}

export default function SpreadsheetUploader({ periodId, onCommit }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [preview, setPreview] = useState<UploadPreviewResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [committing, setCommitting] = useState(false)
  const [error, setError] = useState('')

  const handleFile = async (file: File) => {
    setLoading(true)
    setError('')
    setPreview(null)
    const form = new FormData()
    form.append('file', file)
    try {
      const res = await client.post<UploadPreviewResponse>(`/api/v1/payroll-periods/${periodId}/upload`, form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setPreview(res.data)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  const handleCommit = async () => {
    if (!preview) return
    setCommitting(true)
    try {
      await client.post(`/api/v1/payroll-periods/${periodId}/upload/commit`, { rows: preview.rows })
      setPreview(null)
      onCommit()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setCommitting(false)
    }
  }

  return (
    <div className="space-y-3">
      {/* Download template link */}
      <div className="flex items-center justify-between">
        <p className="text-xs text-gray-500">
          Columns: <code className="bg-gray-100 px-1 rounded">employee_code</code>,{' '}
          <code className="bg-gray-100 px-1 rounded">hours_worked</code>,{' '}
          <code className="bg-gray-100 px-1 rounded">shop_revenue</code> (managers only),{' '}
          <code className="bg-gray-100 px-1 rounded">notes</code> (optional)
        </p>
        <a
          href={`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/api/v1/payroll-periods/${periodId}/upload/template`}
          download
          className="flex items-center gap-1.5 px-3 py-1.5 text-sm border border-brand-300 text-brand-700 rounded-md hover:bg-brand-50 transition-colors whitespace-nowrap"
        >
          <FileDown size={14} />
          Download Template
        </a>
      </div>

      <div
        onDrop={handleDrop}
        onDragOver={(e) => e.preventDefault()}
        onClick={() => inputRef.current?.click()}
        className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center cursor-pointer hover:border-brand-400 hover:bg-brand-50 transition-colors"
      >
        <Upload size={24} className="mx-auto text-gray-400 mb-2" />
        <p className="text-sm text-gray-600">Drop an Excel or CSV file here, or <span className="text-brand-600 font-medium">click to browse</span></p>
        <p className="text-xs text-gray-400 mt-1">Accepted: .xlsx or .csv</p>
        <input ref={inputRef} type="file" accept=".xlsx,.csv" className="hidden" onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])} />
      </div>

      {loading && <p className="text-sm text-gray-500 text-center">Parsing file…</p>}
      {error && <p className="text-sm text-red-600">{error}</p>}

      {preview && (
        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
          <div className="px-4 py-3 bg-gray-50 border-b border-gray-200 flex items-center justify-between">
            <div className="flex items-center gap-3 text-sm">
              <span className="text-gray-700 font-medium">{preview.total_rows} rows</span>
              <span className="text-green-700 flex items-center gap-1"><CheckCircle size={13} /> {preview.valid_rows} valid</span>
              {preview.error_rows > 0 && (
                <span className="text-red-600 flex items-center gap-1"><XCircle size={13} /> {preview.error_rows} errors</span>
              )}
            </div>
            <div className="flex items-center gap-2">
              <button onClick={() => setPreview(null)} className="text-sm text-gray-500 hover:text-gray-700">Cancel</button>
              {preview.error_rows === 0 && (
                <button onClick={handleCommit} disabled={committing} className="px-3 py-1.5 text-sm bg-brand-600 text-white rounded-md hover:bg-brand-700 disabled:opacity-50">
                  {committing ? 'Saving…' : 'Confirm & Save'}
                </button>
              )}
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-3 py-2 font-medium text-gray-600">Row</th>
                  <th className="text-left px-3 py-2 font-medium text-gray-600">Code</th>
                  <th className="text-left px-3 py-2 font-medium text-gray-600">Name</th>
                  <th className="text-right px-3 py-2 font-medium text-gray-600">Hours</th>
                  <th className="text-right px-3 py-2 font-medium text-gray-600">Revenue</th>
                  <th className="text-left px-3 py-2 font-medium text-gray-600">Issues</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {preview.rows.map((row) => (
                  <tr key={row.row_number} className={row.errors.length > 0 ? 'bg-red-50' : ''}>
                    <td className="px-3 py-1.5 text-gray-400">{row.row_number}</td>
                    <td className="px-3 py-1.5 font-mono text-xs">{row.employee_code}</td>
                    <td className="px-3 py-1.5">{row.employee_name || <span className="text-red-500">Not found</span>}</td>
                    <td className="px-3 py-1.5 text-right">{row.hours_worked ?? '—'}</td>
                    <td className="px-3 py-1.5 text-right">{row.shop_revenue ? `£${row.shop_revenue}` : '—'}</td>
                    <td className="px-3 py-1.5">
                      {row.errors.map((e, i) => (
                        <div key={i} className="flex items-center gap-1 text-red-600 text-xs"><XCircle size={11} /> {e}</div>
                      ))}
                      {row.warnings.map((w, i) => (
                        <div key={i} className="flex items-center gap-1 text-yellow-700 text-xs"><AlertTriangle size={11} /> {w}</div>
                      ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
