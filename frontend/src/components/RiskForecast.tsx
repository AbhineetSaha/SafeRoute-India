import { useState, useEffect } from 'react'
import { getTodayForecast } from '../services/api'
import type { RiskForecast as RiskForecastType } from '../types'

const levelColors: Record<string, { bg: string; text: string; border: string }> = {
  low: { bg: 'bg-safe-500/10', text: 'text-safe-400', border: 'border-safe-500/20' },
  moderate: { bg: 'bg-amber-500/10', text: 'text-amber-400', border: 'border-amber-500/20' },
  elevated: { bg: 'bg-orange-500/10', text: 'text-orange-400', border: 'border-orange-500/20' },
  high: { bg: 'bg-danger-500/10', text: 'text-danger-400', border: 'border-danger-500/20' },
}

function riskBarColor(index: number): string {
  if (index >= 2.0) return '#ef4444'
  if (index >= 1.5) return '#f97316'
  if (index >= 1.0) return '#f59e0b'
  if (index >= 0.5) return '#059669'
  return '#10b981'
}

export default function RiskForecast() {
  const [forecast, setForecast] = useState<RiskForecastType | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getTodayForecast()
      .then(setForecast)
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="glass-panel rounded-xl p-4">
        <div className="h-3.5 bg-white/5 rounded w-2/3 mb-2 animate-pulse" />
        <div className="h-3 bg-white/5 rounded w-1/2 animate-pulse" />
      </div>
    )
  }

  if (!forecast) return null

  const colors = levelColors[forecast.risk_level] ?? levelColors.moderate
  const currentHour = new Date().getHours()

  return (
    <div className={`glass-panel rounded-xl p-4 flex flex-col gap-3 ${colors.border} border`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-[10px] text-white/30 font-display font-medium uppercase tracking-wider">Today's Road Safety</p>
          <p className={`text-sm font-display font-bold ${colors.text}`}>{forecast.risk_label}</p>
        </div>
        <div className={`${colors.text} text-[10px] font-display font-semibold px-2.5 py-1 rounded-full ${colors.bg} border ${colors.border}`}>
          {forecast.relative_risk > 1 ? `${forecast.relative_risk}x avg` : 'Below avg'}
        </div>
      </div>

      {/* Hourly mini chart */}
      <div>
        <p className="text-[10px] text-white/25 mb-1.5 font-display">Risk by hour</p>
        <div className="flex items-end gap-px h-10">
          {forecast.hourly_risks.map(h => {
            const maxIdx = Math.max(...forecast.hourly_risks.map(r => r.risk_index), 1)
            const pct = (h.risk_index / maxIdx) * 100
            return (
              <div
                key={h.hour}
                className={`flex-1 rounded-t-sm transition-all ${h.hour === currentHour ? 'ring-1 ring-white/50' : ''}`}
                style={{
                  height: `${Math.max(pct, 5)}%`,
                  backgroundColor: riskBarColor(h.risk_index),
                  opacity: h.hour === currentHour ? 1 : 0.7,
                }}
                title={`${h.label}: ${h.risk_index}x risk (${h.accident_count} accidents)`}
              />
            )
          })}
        </div>
        <div className="flex justify-between text-[9px] text-white/20 mt-1 font-display">
          <span>12A</span>
          <span>6A</span>
          <span>12P</span>
          <span>6P</span>
          <span>11P</span>
        </div>
      </div>

      {forecast.peak_danger_hours.length > 0 && (
        <p className="text-[11px] text-white/40">
          <span className="font-display font-semibold text-white/50">Peak danger: </span>
          {forecast.peak_danger_hours.map(h => {
            const hr = h % 12 || 12
            const ampm = h >= 12 ? 'PM' : 'AM'
            return `${hr} ${ampm}`
          }).join(', ')}
        </p>
      )}

      {forecast.top_causes.length > 0 && (
        <div className="flex flex-col gap-1">
          {forecast.top_causes.slice(0, 3).map(c => (
            <div key={c.cause} className="text-[11px] flex items-start gap-1.5">
              <span className="text-orange-400/60 shrink-0 mt-0.5 text-[8px]">&bull;</span>
              <span className="text-white/35">{c.warning}</span>
            </div>
          ))}
        </div>
      )}

      <p className="text-[10px] text-white/15">
        Based on {forecast.total_historical_accidents.toLocaleString()} accidents on {forecast.day_of_week}s in {forecast.month}
      </p>
    </div>
  )
}
