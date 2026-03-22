import type { SafetyCorridorResponse } from '../types'

type Props = {
  corridor: SafetyCorridorResponse
}

export default function SafetyCorridorAlert({ corridor }: Props) {
  if (corridor.is_currently_safe) return null

  const progressPct = corridor.safe_stretch
    ? Math.min(100, Math.max(5, 100 - (corridor.distance_to_safety_km / 5) * 100))
    : 0

  return (
    <div className="absolute top-4 left-1/2 -translate-x-1/2 z-30 w-80 glass-panel rounded-xl shadow-panel border border-danger-500/20 overflow-hidden animate-slide-down">
      {/* Red-to-green progress bar */}
      <div className="h-1 bg-danger-500/40 relative">
        {corridor.safe_stretch && (
          <div
            className="absolute inset-y-0 right-0 bg-safe-400 transition-all"
            style={{ width: `${progressPct}%` }}
          />
        )}
      </div>

      <div className="p-3.5 flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <p className="text-[10px] font-display font-bold text-danger-400 uppercase tracking-wider">
            High Risk Zone
          </p>
          <span className="text-[10px] bg-danger-500/15 text-danger-400 px-2 py-0.5 rounded-full font-display font-semibold border border-danger-500/15">
            Risk: {Math.round(corridor.current_risk_score * 100)}%
          </span>
        </div>

        {corridor.safe_stretch ? (
          <div className="flex items-center gap-3">
            <div className="flex flex-col items-center">
              <span className="text-lg font-display font-bold text-white/80">
                {corridor.distance_to_safety_km}
              </span>
              <span className="text-[10px] text-white/30 font-display">km</span>
            </div>
            <div className="flex-1">
              <p className="text-[11px] text-white/50 font-medium">to safe stretch</p>
              <p className="text-[11px] text-white/30">~{Math.round(corridor.estimated_minutes)} min at current speed</p>
              {corridor.safe_stretch.police_nearby > 0 && (
                <p className="text-[10px] text-safe-400 mt-0.5">Police station nearby</p>
              )}
              {corridor.safe_stretch.hospitals_nearby > 0 && (
                <p className="text-[10px] text-safe-400">Hospital nearby</p>
              )}
            </div>
          </div>
        ) : (
          <p className="text-[11px] text-danger-300">
            No safe stretch found ahead. Exercise heightened caution.
          </p>
        )}

        {corridor.current_risk_factor && (
          <p className="text-[11px] text-white/35">
            Primary risk: <span className="font-medium text-white/50">{corridor.current_risk_factor.replace(/_/g, ' ')}</span>
          </p>
        )}

        {corridor.intermediate_warnings.length > 0 && (
          <div className="flex gap-1 flex-wrap">
            {corridor.intermediate_warnings.slice(0, 3).map((w, i) => (
              <span key={i} className="text-[10px] bg-orange-500/10 text-orange-400/70 px-1.5 py-0.5 rounded border border-orange-500/10">
                {w.distance_from_current_km}km: {Math.round(w.risk_score * 100)}% risk
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
