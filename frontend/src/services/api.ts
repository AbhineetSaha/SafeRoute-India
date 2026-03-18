import axios from 'axios'
import type { RouteResponse, Hotspot, CommunityReport, OptimalDepartureResponse, RiskForecast, SafetyCorridorResponse, SegmentRisk } from '../types'

const BASE = '/api/v1'

const client = axios.create({
  baseURL: BASE,
  timeout: 30_000,
})

export async function scoreRoutes(
  originLat: number,
  originLon: number,
  destLat: number,
  destLon: number,
  departureHour?: number,
  alternatives: number = 3,
  womenSafetyMode: boolean = false
): Promise<RouteResponse> {
  const { data } = await client.post<RouteResponse>('/routes/score', {
    origin: { lat: originLat, lon: originLon },
    destination: { lat: destLat, lon: destLon },
    departure_hour: departureHour ?? null,
    alternatives,
    women_safety_mode: womenSafetyMode,
  })
  return data
}

export async function getHotspots(
  lat: number,
  lon: number,
  radiusKm: number = 10
): Promise<Hotspot[]> {
  const { data } = await client.get<Hotspot[]>('/accidents/hotspots', {
    params: { lat, lon, radius_km: radiusKm, limit: 100 },
  })
  return data
}

export async function getStats(state?: string) {
  const { data } = await client.get('/accidents/stats', {
    params: state ? { state } : {},
  })
  return data
}

export async function getNearbyReports(
  lat: number,
  lon: number,
  radiusKm: number = 5,
  limit: number = 100
): Promise<CommunityReport[]> {
  const { data } = await client.get<CommunityReport[]>('/reports/nearby', {
    params: { lat, lon, radius_km: radiusKm, limit },
  })
  return data
}

export async function submitReport(
  report: {
    report_type: string
    latitude: number
    longitude: number
    severity: number
    description?: string
  },
  reporterId: string
): Promise<CommunityReport> {
  const { data } = await client.post<CommunityReport>('/reports/', report, {
    headers: { 'X-Reporter-ID': reporterId },
  })
  return data
}

export async function upvoteReport(id: number): Promise<void> {
  await client.post(`/reports/${id}/upvote/`)
}

// ---------------------------------------------------------------------------
// SOS Context
// ---------------------------------------------------------------------------
export type NearbyFacility = {
  poi_type: string
  name: string | null
  distance_m: number
  latitude: number
  longitude: number
}

export type KnownHazard = {
  hazard_type: string
  description: string | null
  severity: number
  distance_m: number
}

export type SOSContext = {
  location_description: string | null
  nearest_police: NearbyFacility | null
  nearest_hospital: NearbyFacility | null
  known_hazards: KnownHazard[]
  accident_profile: string
  shareable_message: string
  emergency_numbers: { name: string; number: string }[]
  timestamp: string
}

export async function getSOSContext(
  latitude: number,
  longitude: number,
  womenSafetyMode: boolean = false
): Promise<SOSContext> {
  const { data } = await client.post<SOSContext>('/sos/context', {
    latitude,
    longitude,
    women_safety_mode: womenSafetyMode,
  })
  return data
}

// ---------------------------------------------------------------------------
// Safety Briefing
// ---------------------------------------------------------------------------
export type DangerZone = {
  location_description: string
  latitude: number
  longitude: number
  reason: string
  severity: string
}

export type SafetyBriefing = {
  summary: string
  warnings: string[]
  recommendations: string[]
  danger_zones: DangerZone[]
}

export async function getRouteBriefing(
  routeGeometry: [number, number][],
  departureHour?: number,
  womenSafetyMode: boolean = false
): Promise<SafetyBriefing> {
  const { data } = await client.post<SafetyBriefing>('/routes/briefing', {
    route_geometry: routeGeometry,
    departure_hour: departureHour ?? null,
    women_safety_mode: womenSafetyMode,
  })
  return data
}

// ---------------------------------------------------------------------------
// Departure Time Optimizer
// ---------------------------------------------------------------------------
export async function getOptimalDeparture(
  originLat: number,
  originLon: number,
  destLat: number,
  destLon: number,
  windowStart?: number,
  windowEnd?: number
): Promise<OptimalDepartureResponse> {
  const { data } = await client.post<OptimalDepartureResponse>('/routes/optimal-departure', {
    origin_lat: originLat,
    origin_lon: originLon,
    dest_lat: destLat,
    dest_lon: destLon,
    window_start: windowStart ?? null,
    window_end: windowEnd ?? null,
  })
  return data
}

// ---------------------------------------------------------------------------
// Daily Risk Forecast
// ---------------------------------------------------------------------------
export async function getTodayForecast(
  lat?: number,
  lon?: number
): Promise<RiskForecast> {
  const { data } = await client.get<RiskForecast>('/forecast/today', {
    params: { ...(lat != null && { lat }), ...(lon != null && { lon }) },
  })
  return data
}

// ---------------------------------------------------------------------------
// Safety Corridor
// ---------------------------------------------------------------------------
export async function getSafetyCorridor(
  latitude: number,
  longitude: number,
  segmentRisks: SegmentRisk[]
): Promise<SafetyCorridorResponse> {
  const { data } = await client.post<SafetyCorridorResponse>('/routes/safety-corridor', {
    latitude,
    longitude,
    segment_risks: segmentRisks,
  })
  return data
}
