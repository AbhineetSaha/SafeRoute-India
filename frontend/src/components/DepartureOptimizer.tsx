import { useState } from 'react'
import { getOptimalDeparture } from '../services/api'
import type { OptimalDepartureResponse } from '../types'

type Props = {
  originLat: number
  originLon: number
  destLat: number
  destLon: number
}

function scoreColor(score: number): string {
  if (score >= 75) return '#057a55'
  if (score >= 50) return '#d97706'
  if (score >= 25) return '#ea580c'
  return '#dc2626'
}

export default function DepartureOptimizer({ originLat, originLon, destLat, destLon }: Props) {
  const [data, setData] = useState<OptimalDepartureResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [open, setOpen] = useState(false)

  async function fetchData() {
    if (data) { setOpen(v => !v); return }
    setLoading(true)
    try {
      const resp = await getOptimalDeparture(originLat, originLon, destLat, destLon)
      setData(resp)
      setOpen(true)
    } catch {
      // silently fail
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mt-2">
      <button
        onClick={fetchData}
        disabled={loading}
        className="flex items-center gap-1.5 bg-indigo-50 text-indigo-700 font-semibold text-xs px-3 py-1.5 rounded-lg hover:bg-indigo-100 transition-colors disabled:opacity-50 w-full justify-center"
      >
        {loading ? (
          <>
            <span className="w-3 h-3 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin" />
            Analyzing hours...
          </>
        ) : (
          <>When should I leave?</>
        )}
      </button>

      {open && data && (
        <div className="mt-2 bg-indigo-50 rounded-lg p-3 flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-indigo-800">24-Hour Safety Profile</p>
            <button onClick={() => setOpen(false)} className="text-xs text-gray-400 hover:text-gray-600">Close</button>
          </div>

          {/* Bar chart */}
          <div className="flex items-end gap-px h-20">
            {data.hourly_scores.map(h => (
              <div
                key={h.hour}
                className="flex-1 rounded-t-sm transition-all hover:opacity-80 relative group cursor-default"
                style={{
                  height: `${h.safety_score}%`,
                  backgroundColor: scoreColor(h.safety_score),
                  minHeight: '2px',
                }}
                title={`${h.label}: Safety ${h.safety_score} (${h.risk_level})`}
              >
                <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 bg-gray-800 text-white text-xs px-1.5 py-0.5 rounded whitespace-nowrap hidden group-hover:block z-10">
                  {h.label}: {h.safety_score}
                </div>
              </div>
            ))}
          </div>
          <div className="flex justify-between text-xs text-gray-400">
            <span>12 AM</span>
            <span>6 AM</span>
            <span>12 PM</span>
            <span>6 PM</span>
            <span>11 PM</span>
          </div>

          {/* Safest / worst summary */}
          <div className="flex gap-2 text-xs">
            <div className="flex-1 bg-green-100 rounded-lg px-2 py-1.5">
              <p className="text-green-800 font-semibold">Safest</p>
              <p className="text-green-700">{data.hourly_scores.find(h => h.hour === data.safest_hour)?.label} — Score {data.safest_score}</p>
            </div>
            <div className="flex-1 bg-red-100 rounded-lg px-2 py-1.5">
              <p className="text-red-800 font-semibold">Most dangerous</p>
              <p className="text-red-700">{data.hourly_scores.find(h => h.hour === data.worst_hour)?.label} — Score {data.worst_score}</p>
            </div>
          </div>

          {data.score_delta > 10 && (
            <p className="text-xs text-indigo-700 bg-indigo-100 rounded px-2 py-1">
              Leaving at {data.hourly_scores.find(h => h.hour === data.safest_hour)?.label} instead of {data.hourly_scores.find(h => h.hour === data.worst_hour)?.label} improves safety by {data.score_delta} points.
            </p>
          )}
        </div>
      )}
    </div>
  )
}
