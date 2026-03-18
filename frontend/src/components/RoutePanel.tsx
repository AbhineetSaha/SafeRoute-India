import { useState } from 'react'
import type { ScoredRoute } from '../types'
import type { SafetyBriefing, DangerZone } from '../services/api'
import { getRouteBriefing } from '../services/api'
import SafetyScore from './SafetyScore'
import RiskProfile from './RiskProfile'
import DepartureOptimizer from './DepartureOptimizer'

type Props = {
  routes: ScoredRoute[]
  recommended: number
  selectedIndex: number
  onSelect: (i: number) => void
  originAddress?: string | null
  destAddress?: string | null
  coverageNote?: string
  womenSafetyMode?: boolean
  departureHour?: number | null
  onDangerZoneClick?: (lat: number, lon: number) => void
  originCoords?: [number, number] | null
  destCoords?: [number, number] | null
}

function formatHour(h: number): string {
  const ampm = h >= 12 ? 'PM' : 'AM'
  const hr = h % 12 || 12
  return `${hr}:00 ${ampm}`
}

function formatCause(c: string): string {
  return c.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
}

function SafetyFactorsCard({ route }: { route: ScoredRoute }) {
  const wsf = route.women_safety_factors
  if (!wsf) return null

  const items = [
    {
      icon: '🚔',
      label: 'Police stations nearby',
      value: wsf.police_stations_nearby,
      color: wsf.police_stations_nearby >= 3 ? 'text-green-600' : wsf.police_stations_nearby >= 1 ? 'text-yellow-600' : 'text-red-600',
    },
    {
      icon: '🏥',
      label: 'Hospitals nearby',
      value: wsf.hospitals_nearby,
      color: wsf.hospitals_nearby >= 2 ? 'text-green-600' : wsf.hospitals_nearby >= 1 ? 'text-yellow-600' : 'text-red-600',
    },
    {
      icon: '⚠️',
      label: 'Community reports',
      value: wsf.community_reports_nearby,
      color: wsf.community_reports_nearby === 0 ? 'text-green-600' : wsf.community_reports_nearby <= 3 ? 'text-yellow-600' : 'text-red-600',
    },
    {
      icon: '💡',
      label: 'Lighting',
      value: wsf.lighting_score,
      color: wsf.lighting_score === 'good' ? 'text-green-600' : wsf.lighting_score === 'moderate' ? 'text-yellow-600' : wsf.lighting_score === 'poor' ? 'text-red-600' : 'text-gray-400',
    },
  ]

  return (
    <div className="mt-2 bg-purple-50 rounded-lg p-2.5 flex flex-col gap-1.5">
      <p className="text-xs font-semibold text-purple-800 flex items-center gap-1">
        🛡️ Safety Breakdown
      </p>
      {route.base_safety_score != null && (
        <div className="flex items-center gap-2 text-xs">
          <span className="text-gray-500">Base score:</span>
          <span className="font-semibold">{route.base_safety_score}</span>
          <span className="text-gray-400">→</span>
          <span className="text-gray-500">Adjusted:</span>
          <span className={`font-bold ${route.safety_score >= 50 ? 'text-green-700' : 'text-red-700'}`}>
            {route.safety_score}
          </span>
        </div>
      )}
      <div className="grid grid-cols-2 gap-1">
        {items.map(item => (
          <div key={item.label} className="flex items-center gap-1.5 text-xs">
            <span>{item.icon}</span>
            <span className="text-gray-500">{item.label}:</span>
            <span className={`font-semibold ${item.color}`}>{item.value}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

export default function RoutePanel({
  routes,
  recommended,
  selectedIndex,
  onSelect,
  originAddress,
  destAddress,
  coverageNote,
  womenSafetyMode,
  departureHour,
  onDangerZoneClick,
  originCoords,
  destCoords,
}: Props) {
  const [expandedRoute, setExpandedRoute] = useState<number | null>(null)
  const [briefings, setBriefings] = useState<Record<number, SafetyBriefing>>({})
  const [briefingLoading, setBriefingLoading] = useState<number | null>(null)

  async function loadBriefing(routeIndex: number, geometry: [number, number][]) {
    if (briefings[routeIndex]) return // already loaded
    setBriefingLoading(routeIndex)
    try {
      const briefing = await getRouteBriefing(
        geometry,
        departureHour ?? undefined,
        womenSafetyMode,
      )
      setBriefings(prev => ({ ...prev, [routeIndex]: briefing }))
    } catch {
      // Silently fail
    } finally {
      setBriefingLoading(null)
    }
  }

  return (
    <div className="bg-white rounded-2xl shadow-lg p-5 flex flex-col gap-4 overflow-y-auto max-h-[80vh]">
      {/* Addresses */}
      {(originAddress || destAddress) && (
        <div className="flex flex-col gap-1 text-xs text-gray-500 border-b pb-3">
          {originAddress && (
            <div className="flex gap-1.5 items-start">
              <span className="text-green-600 font-bold shrink-0">A</span>
              <span className="line-clamp-2">{originAddress}</span>
            </div>
          )}
          {destAddress && (
            <div className="flex gap-1.5 items-start">
              <span className="text-red-600 font-bold shrink-0">B</span>
              <span className="line-clamp-2">{destAddress}</span>
            </div>
          )}
        </div>
      )}

      <h2 className="font-bold text-gray-800 text-base">
        {routes.length} Route{routes.length > 1 ? 's' : ''} Found
      </h2>

      <div className="flex flex-col gap-3">
        {routes.map((route, i) => {
          const isSelected = selectedIndex === i
          const isRecommended = recommended === i
          const isExpanded = expandedRoute === i
          const { accident_summary: as_ } = route

          return (
            <div
              key={i}
              className={`rounded-xl border-2 p-3 cursor-pointer transition-all ${
                isSelected
                  ? womenSafetyMode
                    ? 'border-purple-500 bg-purple-50'
                    : 'border-primary bg-blue-50'
                  : 'border-gray-200 hover:border-gray-300'
              }`}
              onClick={() => onSelect(i)}
            >
              {/* Header */}
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-gray-800">Route {i + 1}</span>
                  {isRecommended && (
                    <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${
                      womenSafetyMode
                        ? 'bg-purple-100 text-purple-700'
                        : 'bg-green-100 text-green-700'
                    }`}>
                      Recommended
                    </span>
                  )}
                </div>
                <SafetyScore score={route.safety_score} riskLevel={route.risk_level} />
              </div>

              {/* Stats row */}
              <div className="flex gap-3 text-xs text-gray-600 mb-2">
                <span>{route.distance_km} km</span>
                <span>·</span>
                <span>{Math.round(route.duration_minutes)} min</span>
                <span>·</span>
                <span className={route.accident_count_nearby > 20 ? 'text-red-600 font-semibold' : ''}>
                  {route.accident_count_nearby} accidents nearby
                </span>
              </div>

              {/* Summary */}
              <p className="text-xs text-gray-500 mb-2 line-clamp-1">{route.summary}</p>

              {/* Accident breakdown */}
              {route.accident_count_nearby > 0 && (
                <div className="flex gap-3 text-xs">
                  {as_.fatal_count > 0 && (
                    <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded-full">
                      {as_.fatal_count} fatal
                    </span>
                  )}
                  {as_.grievous_count > 0 && (
                    <span className="bg-orange-100 text-orange-700 px-2 py-0.5 rounded-full">
                      {as_.grievous_count} grievous
                    </span>
                  )}
                  {as_.minor_count > 0 && (
                    <span className="bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full">
                      {as_.minor_count} minor
                    </span>
                  )}
                </div>
              )}

              {/* Women's Safety Factors */}
              {womenSafetyMode && route.women_safety_factors && (
                <SafetyFactorsCard route={route} />
              )}

              {/* Risk Profile */}
              {route.risk_profile && (
                <RiskProfile profile={route.risk_profile} />
              )}

              {/* Expandable details */}
              <button
                className="mt-2 text-xs text-primary hover:underline"
                onClick={e => {
                  e.stopPropagation()
                  setExpandedRoute(isExpanded ? null : i)
                }}
              >
                {isExpanded ? 'Hide details' : 'Show details'}
              </button>

              {isExpanded && (
                <div className="mt-3 pt-3 border-t border-gray-100 flex flex-col gap-2 text-xs text-gray-600">
                  {as_.most_common_cause && (
                    <div>
                      <span className="font-semibold">Most common cause: </span>
                      {formatCause(as_.most_common_cause)}
                    </div>
                  )}
                  {as_.peak_hour !== null && (
                    <div>
                      <span className="font-semibold">Peak accident hour: </span>
                      {formatHour(as_.peak_hour!)}
                    </div>
                  )}

                  {/* Danger Zones from segment risks */}
                  {route.segment_risks && route.segment_risks.length > 0 && (() => {
                    const topSegments = [...route.segment_risks!]
                      .sort((a, b) => b.risk_score - a.risk_score)
                      .slice(0, 3)
                      .filter(s => s.risk_score > 0.3)
                    if (topSegments.length === 0) return null
                    return (
                      <div className="mt-1">
                        <p className="font-semibold text-red-700 mb-1">Danger Zones:</p>
                        <div className="flex flex-col gap-1">
                          {topSegments.map((seg, j) => (
                            <div
                              key={j}
                              className="flex items-center gap-2 bg-red-50 rounded px-2 py-1 cursor-pointer hover:bg-red-100"
                              onClick={e => {
                                e.stopPropagation()
                                const midLat = (seg.start[0] + seg.end[0]) / 2
                                const midLon = (seg.start[1] + seg.end[1]) / 2
                                onDangerZoneClick?.(midLat, midLon)
                              }}
                            >
                              <span className="w-3 h-3 rounded-full shrink-0" style={{
                                background: `rgb(${Math.round(34 + seg.risk_score * 186)},${Math.round(197 + seg.risk_score * -159)},${Math.round(94 + seg.risk_score * -56)})`,
                              }} />
                              <span className="text-red-800 font-semibold">{Math.round(seg.risk_score * 100)}% risk</span>
                              {seg.top_risk_factor && (
                                <span className="text-red-600">— {seg.top_risk_factor}</span>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )
                  })()}

                  {/* AI Safety Briefing */}
                  {!briefings[i] && (
                    <button
                      className="mt-2 flex items-center gap-1.5 bg-blue-50 text-blue-700 font-semibold px-3 py-1.5 rounded-lg hover:bg-blue-100 transition-colors disabled:opacity-50"
                      onClick={e => {
                        e.stopPropagation()
                        loadBriefing(i, route.geometry)
                      }}
                      disabled={briefingLoading === i}
                    >
                      {briefingLoading === i ? (
                        <>
                          <span className="w-3 h-3 border-2 border-blue-400 border-t-transparent rounded-full animate-spin" />
                          Generating briefing...
                        </>
                      ) : (
                        <>
                          <span>🤖</span>
                          AI Safety Briefing
                        </>
                      )}
                    </button>
                  )}

                  {briefings[i] && (
                    <div className="mt-2 bg-blue-50 rounded-lg p-3 flex flex-col gap-2">
                      <p className="font-semibold text-blue-800 flex items-center gap-1">
                        🤖 AI Safety Briefing
                      </p>
                      <p className="text-gray-700 leading-relaxed">{briefings[i].summary}</p>
                      {briefings[i].warnings.length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {briefings[i].warnings.map((w, j) => (
                            <span key={j} className="bg-orange-100 text-orange-800 px-2 py-0.5 rounded-full">
                              {w}
                            </span>
                          ))}
                        </div>
                      )}
                      {briefings[i].recommendations.length > 0 && (
                        <div>
                          <p className="font-semibold text-blue-700 mb-0.5">Recommendations:</p>
                          <ul className="list-disc list-inside text-gray-600">
                            {briefings[i].recommendations.map((r, j) => (
                              <li key={j}>{r}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {briefings[i].danger_zones.length > 0 && (
                        <div>
                          <p className="font-semibold text-red-700 mb-0.5">Specific Danger Zones:</p>
                          {briefings[i].danger_zones.map((dz, j) => (
                            <div
                              key={j}
                              className="flex items-center gap-1.5 text-red-700 cursor-pointer hover:underline"
                              onClick={e => {
                                e.stopPropagation()
                                onDangerZoneClick?.(dz.latitude, dz.longitude)
                              }}
                            >
                              <span>📍</span>
                              <span>{dz.location_description}</span>
                              <span className="text-gray-500">— {dz.reason}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Departure Time Optimizer */}
                  {originCoords && destCoords && (
                    <DepartureOptimizer
                      originLat={originCoords[0]}
                      originLon={originCoords[1]}
                      destLat={destCoords[0]}
                      destLon={destCoords[1]}
                    />
                  )}

                  {route.instructions.length > 0 && (
                    <div>
                      <p className="font-semibold mb-1">Turn-by-turn:</p>
                      <ol className="list-decimal list-inside flex flex-col gap-0.5 max-h-40 overflow-y-auto">
                        {route.instructions.map((ins, j) => (
                          <li key={j} className="text-gray-500 leading-relaxed">{ins}</li>
                        ))}
                      </ol>
                    </div>
                  )}
                </div>
              )}
            </div>
          )
        })}
      </div>

      {coverageNote && (
        <p className="text-xs text-gray-400 border-t pt-2">{coverageNote}</p>
      )}
    </div>
  )
}
