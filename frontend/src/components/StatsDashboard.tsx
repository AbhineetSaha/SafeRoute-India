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
      <div className="glass-panel rounded-2xl p-5 flex flex-col gap-4">
        <h2 className="text-sm font-display font-bold text-white/70">Accident Statistics</h2>
        <div className="flex items-center justify-center py-8">
          <div className="w-8 h-8 border-2 border-amber-500/30 border-t-amber-400 rounded-full animate-spin" />
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="glass-panel rounded-2xl p-5 flex flex-col gap-4">
        <h2 className="text-sm font-display font-bold text-white/70">Accident Statistics</h2>
        <p className="text-xs text-danger-400">{error}</p>
      </div>
    )
  }

  if (!stats) return null

  const total = stats.total_accidents || 1
  const barData = [
    { label: 'Fatal', count: stats.fatal, color: '#ef4444', textColor: 'text-danger-400' },
    { label: 'Grievous', count: stats.grievous, color: '#f97316', textColor: 'text-orange-400' },
    { label: 'Minor', count: stats.minor, color: '#f59e0b', textColor: 'text-amber-400' },
    { label: 'Other', count: total - stats.fatal - stats.grievous - stats.minor, color: '#475569', textColor: 'text-white/30' },
  ]
  const maxCount = Math.max(...barData.map(b => b.count), 1)

  return (
    <div className="glass-panel rounded-2xl p-5 flex flex-col gap-4 animate-slide-up">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-display font-bold text-white/70">Accident Statistics</h2>
        <select
          value={selectedState}
          onChange={e => setSelectedState(e.target.value)}
          className="text-[10px] bg-white/5 border border-white/8 rounded-lg px-2 py-1.5 text-white/60 focus:outline-none focus:border-amber-500/50 font-body"
        >
          <option value="">All India</option>
          {STATES.filter(Boolean).map(s => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-3 gap-2">
        <div className="bg-amber-500/8 border border-amber-500/10 rounded-xl p-3 text-center">
          <p className="text-xl font-display font-bold text-amber-400">{stats.total_accidents.toLocaleString()}</p>
          <p className="text-[10px] text-white/30 font-display">Total</p>
        </div>
        <div className="bg-danger-500/8 border border-danger-500/10 rounded-xl p-3 text-center">
          <p className="text-xl font-display font-bold text-danger-400">{stats.fatal.toLocaleString()}</p>
          <p className="text-[10px] text-white/30 font-display">Fatal</p>
        </div>
        <div className="bg-safe-500/8 border border-safe-500/10 rounded-xl p-3 text-center">
          <p className="text-xl font-display font-bold text-safe-400">{stats.states_covered}</p>
          <p className="text-[10px] text-white/30 font-display">States</p>
        </div>
      </div>

      {/* Bar chart */}
      <div>
        <p className="text-[10px] font-display font-semibold text-white/30 mb-2 uppercase tracking-wider">Severity Breakdown</p>
        <div className="flex flex-col gap-2">
          {barData.map(b => (
            <div key={b.label} className="flex items-center gap-2">
              <span className={`text-[10px] font-display font-semibold w-14 text-right ${b.textColor}`}>{b.label}</span>
              <div className="flex-1 bg-white/5 rounded-full h-4 overflow-hidden">
                <div
                  className="h-full rounded-full transition-all duration-700 flex items-center justify-end pr-2"
                  style={{
                    width: `${Math.max((b.count / maxCount) * 100, 2)}%`,
                    backgroundColor: b.color,
                    opacity: 0.7,
                  }}
                >
                  <span className="text-[10px] text-white/80 font-display font-semibold">
                    {b.count > 0 ? b.count.toLocaleString() : ''}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {stats.date_range.from && (
        <p className="text-[10px] text-white/15 border-t border-white/5 pt-2">
          Data: {stats.date_range.from} to {stats.date_range.to}
        </p>
      )}
    </div>
  )
}
