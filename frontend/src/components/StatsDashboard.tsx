import { useState, useEffect } from 'react'
import { getStats } from '../services/api'

type Stats = {
  total_accidents: number
  fatal: number
  grievous: number
  minor: number
  states_covered: number
  date_range: { from: string | null; to: string | null }
}

const STATES = ['', 'Delhi', 'Maharashtra', 'Karnataka', 'Tamil Nadu', 'Telangana', 'Rajasthan', 'Uttar Pradesh', 'Haryana']

export default function StatsDashboard() {
  const [stats, setStats] = useState<Stats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedState, setSelectedState] = useState('')

  useEffect(() => {
    setLoading(true)
    setError(null)
    getStats(selectedState || undefined)
      .then(data => setStats(data))
      .catch(e => setError(e?.message || 'Failed to load stats'))
      .finally(() => setLoading(false))
  }, [selectedState])

  if (loading) {
    return (
      <div className="bg-white rounded-2xl shadow-lg p-5 flex flex-col gap-4">
        <h2 className="text-lg font-bold text-gray-900">Accident Statistics</h2>
        <div className="flex items-center justify-center py-8">
          <div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" />
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-white rounded-2xl shadow-lg p-5 flex flex-col gap-4">
        <h2 className="text-lg font-bold text-gray-900">Accident Statistics</h2>
        <p className="text-sm text-red-600">{error}</p>
      </div>
    )
  }

  if (!stats) return null

  const total = stats.total_accidents || 1
  const barData = [
    { label: 'Fatal', count: stats.fatal, color: 'bg-red-500', textColor: 'text-red-700' },
    { label: 'Grievous', count: stats.grievous, color: 'bg-orange-500', textColor: 'text-orange-700' },
    { label: 'Minor', count: stats.minor, color: 'bg-yellow-500', textColor: 'text-yellow-700' },
    { label: 'Other', count: total - stats.fatal - stats.grievous - stats.minor, color: 'bg-gray-400', textColor: 'text-gray-600' },
  ]
  const maxCount = Math.max(...barData.map(b => b.count), 1)

  return (
    <div className="bg-white rounded-2xl shadow-lg p-5 flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-gray-900">Accident Statistics</h2>
        <select
          value={selectedState}
          onChange={e => setSelectedState(e.target.value)}
          className="text-xs border border-gray-300 rounded-lg px-2 py-1 focus:outline-none focus:ring-2 focus:ring-primary"
        >
          <option value="">All India</option>
          {STATES.filter(Boolean).map(s => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-3 gap-2">
        <div className="bg-blue-50 rounded-xl p-3 text-center">
          <p className="text-2xl font-bold text-blue-700">{stats.total_accidents.toLocaleString()}</p>
          <p className="text-xs text-gray-500">Total Accidents</p>
        </div>
        <div className="bg-red-50 rounded-xl p-3 text-center">
          <p className="text-2xl font-bold text-red-700">{stats.fatal.toLocaleString()}</p>
          <p className="text-xs text-gray-500">Fatal</p>
        </div>
        <div className="bg-green-50 rounded-xl p-3 text-center">
          <p className="text-2xl font-bold text-green-700">{stats.states_covered}</p>
          <p className="text-xs text-gray-500">States Covered</p>
        </div>
      </div>

      {/* Bar chart */}
      <div>
        <p className="text-xs font-semibold text-gray-600 mb-2">Severity Breakdown</p>
        <div className="flex flex-col gap-2">
          {barData.map(b => (
            <div key={b.label} className="flex items-center gap-2">
              <span className={`text-xs font-semibold w-16 text-right ${b.textColor}`}>{b.label}</span>
              <div className="flex-1 bg-gray-100 rounded-full h-5 overflow-hidden">
                <div
                  className={`${b.color} h-full rounded-full transition-all duration-500 flex items-center justify-end pr-2`}
                  style={{ width: `${Math.max((b.count / maxCount) * 100, 2)}%` }}
                >
                  <span className="text-xs text-white font-semibold">
                    {b.count > 0 ? b.count.toLocaleString() : ''}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Date range */}
      {stats.date_range.from && (
        <p className="text-xs text-gray-400 border-t pt-2">
          Data range: {stats.date_range.from} to {stats.date_range.to}
        </p>
      )}
    </div>
  )
}
