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
    <div className="absolute top-4 left-1/2 -translate-x-1/2 z-30 w-80 bg-white rounded-xl shadow-xl border border-red-200 overflow-hidden">
      {/* Red-to-green progress bar */}
      <div className="h-1.5 bg-red-400 relative">
        {corridor.safe_stretch && (
          <div
            className="absolute inset-y-0 right-0 bg-green-400 transition-all"
            style={{ width: `${progressPct}%` }}
          />
        )}
      </div>

      <div className="p-3 flex flex-col gap-2">
        <div className="flex items-center justify-between">
          <p className="text-xs font-bold text-red-700">
            High Risk Zone
          </p>
          <span className="text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded-full font-semibold">
            Risk: {Math.round(corridor.current_risk_score * 100)}%
          </span>
        </div>

        {corridor.safe_stretch ? (
          <div className="flex items-center gap-3">
            <div className="flex flex-col items-center">
              <span className="text-lg font-bold text-gray-800">
                {corridor.distance_to_safety_km}
              </span>
              <span className="text-xs text-gray-500">km</span>
            </div>
            <div className="flex-1">
              <p className="text-xs text-gray-700 font-medium">to safe stretch</p>
              <p className="text-xs text-gray-500">~{Math.round(corridor.estimated_minutes)} min at current speed</p>
              {corridor.safe_stretch.police_nearby > 0 && (
                <p className="text-xs text-green-600 mt-0.5">Police station nearby</p>
              )}
              {corridor.safe_stretch.hospitals_nearby > 0 && (
                <p className="text-xs text-green-600">Hospital nearby</p>
              )}
            </div>
          </div>
        ) : (
          <p className="text-xs text-red-600">
            No safe stretch found ahead. Exercise heightened caution.
          </p>
        )}

        {corridor.current_risk_factor && (
          <p className="text-xs text-gray-500">
            Primary risk: <span className="font-medium text-gray-700">{corridor.current_risk_factor.replace(/_/g, ' ')}</span>
          </p>
        )}

        {corridor.intermediate_warnings.length > 0 && (
          <div className="flex gap-1 flex-wrap">
            {corridor.intermediate_warnings.slice(0, 3).map((w, i) => (
              <span key={i} className="text-xs bg-orange-100 text-orange-700 px-1.5 py-0.5 rounded">
                {w.distance_from_current_km}km: {Math.round(w.risk_score * 100)}% risk
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
