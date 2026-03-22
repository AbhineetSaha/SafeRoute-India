export type Coordinate = {
  lat: number
  lon: number
}

export type RiskLevel = 'low' | 'moderate' | 'high' | 'very_high'

export type LightingScore = 'good' | 'moderate' | 'poor' | 'unknown'

export type AccidentSummary = {
  total_accidents: number
  fatal_count: number
  grievous_count: number
  minor_count: number
  most_common_cause: string | null
  peak_hour: number | null
}

export type WomenSafetyFactors = {
  police_stations_nearby: number
  hospitals_nearby: number
  community_reports_nearby: number
  lighting_score: LightingScore
}

export type SegmentRisk = {
  start: [number, number]  // [lat, lon]
  end: [number, number]
  risk_score: number       // 0.0 (safe) to 1.0 (dangerous)
  top_risk_factor: string | null
}

export type CauseBreakdown = {
  cause: string
  count: number
  percentage: number
}

export type WeatherBreakdown = {
  condition: string
  count: number
  percentage: number
}

export type TopCause = {
  cause: string
  percentage: number
  is_controllable: boolean
}

export type RiskProfile = {
  cause_breakdown: CauseBreakdown[]
  weather_breakdown: WeatherBreakdown[]
  controllability: number
  controllability_label: 'high' | 'moderate' | 'low'
  top_causes: TopCause[]
}

export type ScoredRoute = {
  route_index: number
  geometry: [number, number][]  // [lat, lon][]
  distance_km: number
  duration_minutes: number
  safety_score: number
  risk_level: RiskLevel
  accident_count_nearby: number
  accident_summary: AccidentSummary
  summary: string
  instructions: string[]
  women_safety_factors?: WomenSafetyFactors | null
  base_safety_score?: number | null
  segment_risks?: SegmentRisk[] | null
  risk_profile?: RiskProfile | null
}

export type RecommendationFactor = {
  category: string
  short: string
  detail: string | null
  advantage_magnitude: number
}

export type RecommendationExplanation = {
  headline: string
  factors: RecommendationFactor[]
  score_comparison: string
  close_call: boolean
  close_call_note: string | null
}

export type RouteResponse = {
  routes: ScoredRoute[]
  recommended_index: number
  recommendation_explanation?: RecommendationExplanation | null
  origin_address: string | null
  destination_address: string | null
  data_coverage_note: string
}

export type Hotspot = {
  latitude: number
  longitude: number
  accident_count: number
  weighted_score: number
  dominant_severity: string
  radius_km: number
}

export type CommunityReport = {
  id: number
  report_type: string
  latitude: number
  longitude: number
  description: string | null
  severity: number
  upvotes: number
  status: string
  created_at: string
}

export type RouteFormState = {
  originLat: string
  originLon: string
  destLat: string
  destLon: string
  departureHour: string
}

// --- Departure Time Optimizer ---
export type HourlyScore = {
  hour: number
  safety_score: number
  risk_level: string
  label: string
}

export type OptimalDepartureResponse = {
  hourly_scores: HourlyScore[]
  safest_hour: number
  safest_score: number
  worst_hour: number
  worst_score: number
  score_delta: number
  route_distance_km: number
  route_duration_minutes: number
}

// --- Daily Risk Forecast ---
export type HourlyRisk = {
  hour: number
  risk_index: number
  accident_count: number
  label: string
}

export type CauseAlert = {
  cause: string
  percentage: number
  warning: string
}

export type RiskForecast = {
  risk_level: string
  risk_label: string
  relative_risk: number
  hourly_risks: HourlyRisk[]
  top_causes: CauseAlert[]
  peak_danger_hours: number[]
  day_of_week: string
  month: string
  total_historical_accidents: number
}

// --- Safety Corridor ---
export type SafeStretch = {
  start: [number, number]
  end: [number, number]
  risk_score: number
  police_nearby: number
  hospitals_nearby: number
  reason: string
}

export type IntermediateWarning = {
  risk_score: number
  top_risk_factor: string | null
  distance_from_current_km: number
}

export type SafetyCorridorResponse = {
  current_segment_index: number
  current_risk_score: number
  current_risk_factor: string | null
  safe_stretch: SafeStretch | null
  distance_to_safety_km: number
  estimated_minutes: number
  intermediate_warnings: IntermediateWarning[]
  is_currently_safe: boolean
  message: string
}
