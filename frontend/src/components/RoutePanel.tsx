import { useState } from 'react'
import type { ScoredRoute, RecommendationExplanation } from '../types'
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
  recommendationExplanation?: RecommendationExplanation | null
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
      icon: '\uD83D\uDE94',
      label: 'Police stations',
      value: wsf.police_stations_nearby,
      color: wsf.police_stations_nearby >= 3 ? 'text-safe-400' : wsf.police_stations_nearby >= 1 ? 'text-amber-400' : 'text-danger-400',
    },
    {
      icon: '\uD83C\uDFE5',
      label: 'Hospitals',
      value: wsf.hospitals_nearby,
      color: wsf.hospitals_nearby >= 2 ? 'text-safe-400' : wsf.hospitals_nearby >= 1 ? 'text-amber-400' : 'text-danger-400',
    },
    {
      icon: '\u26A0\uFE0F',
      label: 'Reports',
      value: wsf.community_reports_nearby,
      color: wsf.community_reports_nearby === 0 ? 'text-safe-400' : wsf.community_reports_nearby <= 3 ? 'text-amber-400' : 'text-danger-400',
    },
    {
      icon: '\uD83D\uDCA1',
      label: 'Lighting',
      value: wsf.lighting_score,
      color: wsf.lighting_score === 'good' ? 'text-safe-400' : wsf.lighting_score === 'moderate' ? 'text-amber-400' : wsf.lighting_score === 'poor' ? 'text-danger-400' : 'text-white/30',
    },
  ]

  return (
    <div className="mt-2 bg-purple-500/10 border border-purple-500/15 rounded-lg p-2.5 flex flex-col gap-1.5">
      <p className="text-[10px] font-display font-semibold text-purple-300 uppercase tracking-wider">Safety Breakdown</p>
      {route.base_safety_score != null && (
        <div className="flex items-center gap-2 text-xs">
          <span className="text-white/40">Base:</span>
          <span className="font-display font-semibold text-white/60">{route.base_safety_score}</span>
          <span className="text-white/20">&rarr;</span>
          <span className="text-white/40">Adjusted:</span>
          <span className={`font-display font-bold ${route.safety_score >= 50 ? 'text-safe-400' : 'text-danger-400'}`}>
            {route.safety_score}
          </span>
        </div>
      )}
      <div className="grid grid-cols-2 gap-1">
        {items.map(item => (
          <div key={item.label} className="flex items-center gap-1.5 text-[11px]">
            <span className="text-xs">{item.icon}</span>
            <span className="text-white/40">{item.label}:</span>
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
  recommendationExplanation,
}: Props) {
  const [expandedRoute, setExpandedRoute] = useState<number | null>(null)
  const [briefings, setBriefings] = useState<Record<number, SafetyBriefing>>({})
  const [briefingLoading, setBriefingLoading] = useState<number | null>(null)

  async function loadBriefing(routeIndex: number, geometry: [number, number][]) {
    if (briefings[routeIndex]) return
    setBriefingLoading(routeIndex)
    try {
      const briefing = await getRouteBriefing(
        geometry,
        departureHour ?? undefined,
        womenSafetyMode,
      )
      setBriefings(prev => ({ ...prev, [routeIndex]: briefing }))
    } catch {
    } finally {
      setBriefingLoading(null)
    }
  }

  return (
    <div className="glass-panel rounded-2xl p-5 flex flex-col gap-4 overflow-y-auto max-h-[80vh] animate-slide-up">
      {/* Addresses */}
      {(originAddress || destAddress) && (
        <div className="flex flex-col gap-1.5 text-xs border-b border-white/5 pb-3">
          {originAddress && (
            <div className="flex gap-2 items-start">
              <span className="w-4 h-4 rounded-full bg-safe-500/20 flex items-center justify-center text-safe-400 text-[9px] font-display font-bold shrink-0 mt-0.5">A</span>
              <span className="text-white/40 line-clamp-2">{originAddress}</span>
            </div>
          )}
          {destAddress && (
            <div className="flex gap-2 items-start">
              <span className="w-4 h-4 rounded-full bg-danger-500/20 flex items-center justify-center text-danger-400 text-[9px] font-display font-bold shrink-0 mt-0.5">B</span>
              <span className="text-white/40 line-clamp-2">{destAddress}</span>
            </div>
          )}
        </div>
      )}

      <h2 className="font-display font-bold text-white/80 text-sm">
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
              className={`rounded-xl border p-3.5 cursor-pointer transition-all duration-200 ${
                isSelected
                  ? womenSafetyMode
                    ? 'border-purple-500/40 bg-purple-500/8'
                    : 'border-amber-500/30 bg-amber-500/5'
                  : 'border-white/6 hover:border-white/12 bg-white/[0.02] hover:bg-white/[0.04]'
              }`}
              onClick={() => onSelect(i)}
            >
              {/* Header */}
              <div className="flex items-center justify-between mb-2.5">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-display font-bold text-white/70">Route {i + 1}</span>
                  {isRecommended && (
                    <span className={`text-[10px] px-2 py-0.5 rounded-full font-display font-semibold ${
                      womenSafetyMode
                        ? 'bg-purple-500/15 text-purple-300 border border-purple-500/20'
                        : 'bg-safe-500/15 text-safe-400 border border-safe-500/20'
                    }`}>
                      Recommended
                    </span>
                  )}
                </div>
                <SafetyScore score={route.safety_score} riskLevel={route.risk_level} />
              </div>

              {/* Recommendation explanation */}
              {isRecommended && recommendationExplanation && (
                <div className={`rounded-lg px-2.5 py-2 mb-2 ${
                  womenSafetyMode
                    ? 'bg-purple-500/8 border border-purple-500/15'
                    : 'bg-safe-500/8 border border-safe-500/15'
                }`}>
                  <p className={`text-[11px] font-display font-semibold ${
                    womenSafetyMode ? 'text-purple-300' : 'text-safe-300'
                  }`}>
                    {recommendationExplanation.headline}
                  </p>
                  {recommendationExplanation.close_call && recommendationExplanation.close_call_note && (
                    <p className="text-[10px] text-amber-300/70 italic mt-1">
                      {recommendationExplanation.close_call_note}
                    </p>
                  )}
                  {recommendationExplanation.factors.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-1.5">
                      {recommendationExplanation.factors.slice(0, 3).map((f, j) => (
                        <span
                          key={j}
                          className={`text-[10px] px-2 py-0.5 rounded-full font-display ${
                            womenSafetyMode
                              ? 'bg-purple-500/10 text-purple-300/80 border border-purple-500/15'
                              : 'bg-safe-500/10 text-safe-400/80 border border-safe-500/15'
                          }`}
                          title={f.detail || undefined}
                        >
                          {f.short}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Stats row */}
              <div className="flex gap-3 text-[11px] text-white/40 mb-2 font-body">
                <span>{route.distance_km} km</span>
                <span className="text-white/15">&middot;</span>
                <span>{Math.round(route.duration_minutes)} min</span>
                <span className="text-white/15">&middot;</span>
                <span className={route.accident_count_nearby > 20 ? 'text-danger-400 font-semibold' : ''}>
                  {route.accident_count_nearby} accidents
                </span>
              </div>

              {/* Summary */}
              <p className="text-[11px] text-white/25 mb-2 line-clamp-1 font-body">{route.summary}</p>

              {/* Accident breakdown pills */}
              {route.accident_count_nearby > 0 && (
                <div className="flex gap-2 text-[10px]">
                  {as_.fatal_count > 0 && (
                    <span className="bg-danger-500/15 text-danger-400 px-2 py-0.5 rounded-full border border-danger-500/20">
                      {as_.fatal_count} fatal
                    </span>
                  )}
                  {as_.grievous_count > 0 && (
                    <span className="bg-orange-500/15 text-orange-400 px-2 py-0.5 rounded-full border border-orange-500/20">
                      {as_.grievous_count} grievous
                    </span>
                  )}
                  {as_.minor_count > 0 && (
                    <span className="bg-amber-500/15 text-amber-400 px-2 py-0.5 rounded-full border border-amber-500/20">
                      {as_.minor_count} minor
                    </span>
                  )}
                </div>
              )}

              {womenSafetyMode && route.women_safety_factors && (
                <SafetyFactorsCard route={route} />
              )}

              {route.risk_profile && (
                <RiskProfile profile={route.risk_profile} />
              )}

              {/* Expand toggle */}
              <button
                className="mt-2.5 text-[11px] text-amber-400/60 hover:text-amber-400 transition-colors font-display font-medium"
                onClick={e => {
                  e.stopPropagation()
                  setExpandedRoute(isExpanded ? null : i)
                }}
              >
                {isExpanded ? '\u25B4 Hide details' : '\u25BE Show details'}
              </button>

              {isExpanded && (
                <div className="mt-3 pt-3 border-t border-white/5 flex flex-col gap-2.5 text-[11px] text-white/50 animate-slide-down">
                  {as_.most_common_cause && (
                    <div>
                      <span className="font-display font-semibold text-white/60">Most common cause: </span>
                      {formatCause(as_.most_common_cause)}
                    </div>
                  )}
                  {as_.peak_hour !== null && (
                    <div>
                      <span className="font-display font-semibold text-white/60">Peak accident hour: </span>
                      {formatHour(as_.peak_hour!)}
                    </div>
                  )}

                  {/* Danger Zones */}
                  {route.segment_risks && route.segment_risks.length > 0 && (() => {
                    const topSegments = [...route.segment_risks!]
                      .sort((a, b) => b.risk_score - a.risk_score)
                      .slice(0, 3)
                      .filter(s => s.risk_score > 0.3)
                    if (topSegments.length === 0) return null
                    return (
                      <div className="mt-1">
                        <p className="font-display font-semibold text-danger-400 mb-1.5 text-[10px] uppercase tracking-wider">Danger Zones</p>
                        <div className="flex flex-col gap-1">
                          {topSegments.map((seg, j) => (
                            <div
                              key={j}
                              className="flex items-center gap-2 bg-danger-500/8 border border-danger-500/10 rounded-lg px-2.5 py-1.5 cursor-pointer hover:bg-danger-500/15 transition-colors"
                              onClick={e => {
                                e.stopPropagation()
                                const midLat = (seg.start[0] + seg.end[0]) / 2
                                const midLon = (seg.start[1] + seg.end[1]) / 2
                                onDangerZoneClick?.(midLat, midLon)
                              }}
                            >
                              <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{
                                background: `rgb(${Math.round(16 + seg.risk_score * 223)},${Math.round(185 + seg.risk_score * -117)},${Math.round(129 + seg.risk_score * -61)})`,
                                boxShadow: `0 0 6px rgb(${Math.round(16 + seg.risk_score * 223)},${Math.round(185 + seg.risk_score * -117)},${Math.round(129 + seg.risk_score * -61)})40`,
                              }} />
                              <span className="text-danger-300 font-semibold">{Math.round(seg.risk_score * 100)}% risk</span>
                              {seg.top_risk_factor && (
                                <span className="text-white/30">&mdash; {seg.top_risk_factor}</span>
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
                      className="mt-1 flex items-center justify-center gap-2 bg-amber-500/10 text-amber-400 font-display font-semibold text-[11px] px-3 py-2 rounded-lg hover:bg-amber-500/15 transition-all disabled:opacity-40 border border-amber-500/15"
                      onClick={e => {
                        e.stopPropagation()
                        loadBriefing(i, route.geometry)
                      }}
                      disabled={briefingLoading === i}
                    >
                      {briefingLoading === i ? (
                        <>
                          <span className="w-3 h-3 border-2 border-amber-500/30 border-t-amber-400 rounded-full animate-spin" />
                          Generating briefing...
                        </>
                      ) : (
                        <>AI Safety Briefing</>
                      )}
                    </button>
                  )}

                  {briefings[i] && (
                    <div className="mt-1 bg-amber-500/5 border border-amber-500/10 rounded-lg p-3 flex flex-col gap-2">
                      <p className="font-display font-semibold text-amber-400 text-[10px] uppercase tracking-wider">AI Safety Briefing</p>
                      <p className="text-white/50 leading-relaxed text-[11px]">{briefings[i].summary}</p>
                      {briefings[i].warnings.length > 0 && (
                        <div className="flex flex-wrap gap-1.5">
                          {briefings[i].warnings.map((w, j) => (
                            <span key={j} className="bg-orange-500/15 text-orange-300 px-2 py-0.5 rounded-full text-[10px] border border-orange-500/15">
                              {w}
                            </span>
                          ))}
                        </div>
                      )}
                      {briefings[i].recommendations.length > 0 && (
                        <div>
                          <p className="font-display font-semibold text-amber-400/70 mb-1 text-[10px]">Recommendations</p>
                          <ul className="flex flex-col gap-0.5 text-white/40">
                            {briefings[i].recommendations.map((r, j) => (
                              <li key={j} className="flex items-start gap-1.5">
                                <span className="text-amber-500/50 mt-0.5">&bull;</span>
                                {r}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {briefings[i].danger_zones.length > 0 && (
                        <div>
                          <p className="font-display font-semibold text-danger-400/70 mb-1 text-[10px]">Danger Zones</p>
                          {briefings[i].danger_zones.map((dz, j) => (
                            <div
                              key={j}
                              className="flex items-center gap-1.5 text-danger-300/70 cursor-pointer hover:text-danger-300 transition-colors"
                              onClick={e => {
                                e.stopPropagation()
                                onDangerZoneClick?.(dz.latitude, dz.longitude)
                              }}
                            >
                              <span className="w-1.5 h-1.5 rounded-full bg-danger-400" />
                              <span>{dz.location_description}</span>
                              <span className="text-white/20">&mdash; {dz.reason}</span>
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
                      <p className="font-display font-semibold text-white/50 mb-1.5 text-[10px] uppercase tracking-wider">Turn-by-turn</p>
                      <ol className="flex flex-col gap-0.5 max-h-40 overflow-y-auto">
                        {route.instructions.map((ins, j) => (
                          <li key={j} className="text-white/30 leading-relaxed flex items-start gap-2">
                            <span className="text-amber-500/30 font-display text-[9px] mt-0.5 shrink-0 w-4 text-right">{j + 1}</span>
                            {ins}
                          </li>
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
        <p className="text-[10px] text-white/20 border-t border-white/5 pt-2">{coverageNote}</p>
      )}
    </div>
  )
}
