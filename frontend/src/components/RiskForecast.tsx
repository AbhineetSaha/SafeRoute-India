import { useState, useEffect } from 'react'
import { getTodayForecast } from '../services/api'
import type { RiskForecast as RiskForecastType } from '../types'

const levelColors: Record<string, { bg: string; text: string; border: string }> = {
  low: { bg: 'bg-green-50', text: 'text-green-700', border: 'border-green-200' },
  moderate: { bg: 'bg-yellow-50', text: 'text-yellow-700', border: 'border-yellow-200' },
  elevated: { bg: 'bg-orange-50', text: 'text-orange-700', border: 'border-orange-200' },
  high: { bg: 'bg-red-50', text: 'text-red-700', border: 'border-red-200' },
}

function riskBarColor(index: number): string {
  if (index >= 2.0) return '#dc2626'
  if (index >= 1.5) return '#ea580c'
  if (index >= 1.0) return '#d97706'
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
      <div className="bg-white rounded-xl shadow p-4 animate-pulse">
        <div className="h-4 bg-gray-200 rounded w-2/3 mb-2" />
        <div className="h-3 bg-gray-200 rounded w-1/2" />
      </div>
    )
  }

  if (!forecast) return null

  const colors = levelColors[forecast.risk_level] ?? levelColors.moderate
  const currentHour = new Date().getHours()

  return (
    <div className={`${colors.bg} border ${colors.border} rounded-xl shadow p-4 flex flex-col gap-3`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs text-gray-500 font-medium">Today's Road Safety</p>
          <p className={`text-sm font-bold ${colors.text}`}>{forecast.risk_label}</p>
        </div>
        <div className={`${colors.text} text-xs font-semibold px-2 py-1 rounded-full border ${colors.border}`}>
          {forecast.relative_risk > 1 ? `${forecast.relative_risk}x avg risk` : 'Below average risk'}
        </div>
      </div>

      {/* Hourly mini chart */}
      <div>
        <p className="text-xs text-gray-500 mb-1">Risk by hour</p>
        <div className="flex items-end gap-px h-10">
          {forecast.hourly_risks.map(h => {
            const maxIdx = Math.max(...forecast.hourly_risks.map(r => r.risk_index), 1)
            const pct = (h.risk_index / maxIdx) * 100
            return (
              <div
                key={h.hour}
                className={`flex-1 rounded-t-sm ${h.hour === currentHour ? 'ring-1 ring-gray-800' : ''}`}
                style={{
                  height: `${Math.max(pct, 5)}%`,
                  backgroundColor: riskBarColor(h.risk_index),
                }}
                title={`${h.label}: ${h.risk_index}x risk (${h.accident_count} accidents)`}
              />
            )
          })}
        </div>
        <div className="flex justify-between text-xs text-gray-400 mt-0.5">
          <span>12A</span>
          <span>6A</span>
          <span>12P</span>
          <span>6P</span>
          <span>11P</span>
        </div>
      </div>

      {/* Peak hours */}
      {forecast.peak_danger_hours.length > 0 && (
        <p className="text-xs text-gray-600">
          <span className="font-semibold">Peak danger: </span>
          {forecast.peak_danger_hours.map(h => {
            const hr = h % 12 || 12
            const ampm = h >= 12 ? 'PM' : 'AM'
            return `${hr} ${ampm}`
          }).join(', ')}
        </p>
      )}

      {/* Top causes */}
      {forecast.top_causes.length > 0 && (
        <div className="flex flex-col gap-1">
          {forecast.top_causes.slice(0, 3).map(c => (
            <div key={c.cause} className="text-xs flex items-start gap-1.5">
              <span className="text-orange-500 shrink-0 mt-0.5">!</span>
              <span className="text-gray-600">{c.warning}</span>
            </div>
          ))}
        </div>
      )}

      <p className="text-xs text-gray-400">
        Based on {forecast.total_historical_accidents.toLocaleString()} accidents on {forecast.day_of_week}s in {forecast.month}
      </p>
    </div>
  )
}
