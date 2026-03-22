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
  if (score >= 75) return '#10b981'
  if (score >= 50) return '#f59e0b'
  if (score >= 25) return '#f97316'
  return '#ef4444'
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
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mt-1">
      <button
        onClick={fetchData}
        disabled={loading}
        className="flex items-center justify-center gap-2 bg-indigo-500/10 text-indigo-400 font-display font-semibold text-[11px] px-3 py-2 rounded-lg hover:bg-indigo-500/15 transition-all disabled:opacity-40 w-full border border-indigo-500/15"
      >
        {loading ? (
          <>
            <span className="w-3 h-3 border-2 border-indigo-500/30 border-t-indigo-400 rounded-full animate-spin" />
            Analyzing hours...
          </>
        ) : (
          <>When should I leave?</>
        )}
      </button>

      {open && data && (
        <div className="mt-2 bg-indigo-500/8 border border-indigo-500/15 rounded-lg p-3 flex flex-col gap-2.5 animate-slide-down">
          <div className="flex items-center justify-between">
            <p className="text-[10px] font-display font-semibold text-indigo-300 uppercase tracking-wider">24-Hour Safety Profile</p>
            <button onClick={() => setOpen(false)} className="text-[10px] text-white/25 hover:text-white/50 transition-colors font-display">Close</button>
          </div>

          {/* Bar chart */}
          <div className="flex items-end gap-px h-16">
            {data.hourly_scores.map(h => (
              <div
                key={h.hour}
                className="flex-1 rounded-t-sm transition-all hover:opacity-100 relative group cursor-default"
                style={{
                  height: `${h.safety_score}%`,
                  backgroundColor: scoreColor(h.safety_score),
                  opacity: 0.7,
                  minHeight: '2px',
                }}
                title={`${h.label}: Safety ${h.safety_score} (${h.risk_level})`}
              >
                <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 glass-panel text-white/80 text-[10px] px-2 py-1 rounded whitespace-nowrap hidden group-hover:block z-10 font-display">
                  {h.label}: {h.safety_score}
                </div>
              </div>
            ))}
          </div>
          <div className="flex justify-between text-[9px] text-white/20 font-display">
            <span>12 AM</span>
            <span>6 AM</span>
            <span>12 PM</span>
            <span>6 PM</span>
            <span>11 PM</span>
          </div>

          <div className="flex gap-2 text-[11px]">
            <div className="flex-1 bg-safe-500/10 border border-safe-500/15 rounded-lg px-2.5 py-2">
              <p className="text-safe-400 font-display font-semibold text-[10px]">Safest</p>
              <p className="text-white/40">{data.hourly_scores.find(h => h.hour === data.safest_hour)?.label} &mdash; Score {data.safest_score}</p>
            </div>
            <div className="flex-1 bg-danger-500/10 border border-danger-500/15 rounded-lg px-2.5 py-2">
              <p className="text-danger-400 font-display font-semibold text-[10px]">Most dangerous</p>
              <p className="text-white/40">{data.hourly_scores.find(h => h.hour === data.worst_hour)?.label} &mdash; Score {data.worst_score}</p>
            </div>
          </div>

          {data.score_delta > 10 && (
            <p className="text-[11px] text-indigo-300/70 bg-indigo-500/10 rounded-lg px-2.5 py-1.5 border border-indigo-500/10">
              Leaving at {data.hourly_scores.find(h => h.hour === data.safest_hour)?.label} instead of {data.hourly_scores.find(h => h.hour === data.worst_hour)?.label} improves safety by {data.score_delta} points.
            </p>
          )}
        </div>
      )}
    </div>
  )
}
