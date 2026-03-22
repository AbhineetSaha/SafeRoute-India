import { useEffect } from 'react'
import {
  MapContainer,
  TileLayer,
  Polyline,
  CircleMarker,
  Marker,
  Popup,
  useMap,
  useMapEvents,
} from 'react-leaflet'
import type { LatLngExpression } from 'leaflet'
import L from 'leaflet'
import type { ScoredRoute, Hotspot, CommunityReport, SegmentRisk } from '../types'
import { upvoteReport } from '../services/api'

import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'

delete (L.Icon.Default.prototype as any)._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
})

const ROUTE_COLORS = ['#e5a00f', '#a78bfa', '#34d399']
const SELECTED_WEIGHT = 5
const UNSELECTED_WEIGHT = 3
const UNSELECTED_OPACITY = 0.35

function riskColor(risk: number): string {
  const r = Math.round(16 + risk * (239 - 16))
  const g = Math.round(185 + risk * (68 - 185))
  const b = Math.round(129 + risk * (68 - 129))
  return `rgb(${r},${g},${b})`
}

function BoundsUpdater({ routes }: { routes: ScoredRoute[] }) {
  const map = useMap()
  useEffect(() => {
    if (!routes.length) return
    const allCoords = routes.flatMap(r => r.geometry as [number, number][])
    if (allCoords.length === 0) return
    const bounds = L.latLngBounds(allCoords.map(([lat, lon]) => [lat, lon]))
    map.fitBounds(bounds, { padding: [40, 40] })
  }, [routes, map])
  return null
}

const REPORT_TYPE_LABELS: Record<string, string> = {
  harassment: 'Harassment',
  poor_lighting: 'Poor Lighting',
  unsafe_area: 'Unsafe Area',
  stalking: 'Stalking',
  unsafe_transport: 'Unsafe Transport',
  positive_safe_area: 'Safe Area',
  other: 'Other',
}

const REPORT_TYPE_COLORS: Record<string, string> = {
  harassment: '#ef4444',
  poor_lighting: '#f59e0b',
  unsafe_area: '#f97316',
  stalking: '#ef4444',
  unsafe_transport: '#a855f7',
  positive_safe_area: '#10b981',
  other: '#6b7280',
}

type Props = {
  routes: ScoredRoute[]
  selectedIndex: number
  hotspots: Hotspot[]
  showHotspots: boolean
  origin?: [number, number] | null
  destination?: [number, number] | null
  womenSafetyMode?: boolean
  communityReports?: CommunityReport[]
  onMapClick?: (lat: number, lon: number) => void
}

function MapClickHandler({ onClick }: { onClick?: (lat: number, lon: number) => void }) {
  useMapEvents({
    click(e) {
      onClick?.(e.latlng.lat, e.latlng.lng)
    },
  })
  return null
}

const originIcon = L.divIcon({
  html: `<div style="background:#10b981;width:16px;height:16px;border-radius:50%;border:3px solid #0a0e1a;box-shadow:0 0 10px rgba(16,185,129,0.6)"></div>`,
  iconSize: [16, 16],
  className: '',
})
const destIcon = L.divIcon({
  html: `<div style="background:#ef4444;width:16px;height:16px;border-radius:50%;border:3px solid #0a0e1a;box-shadow:0 0 10px rgba(239,68,68,0.6)"></div>`,
  iconSize: [16, 16],
  className: '',
})

function reportIcon(reportType: string) {
  const color = REPORT_TYPE_COLORS[reportType] || '#6b7280'
  const isSafe = reportType === 'positive_safe_area'
  const symbol = isSafe ? '\u2713' : '\u26A0'
  return L.divIcon({
    html: `<div style="
      background:${color};
      width:24px;height:24px;
      border-radius:50%;
      border:2px solid #0a0e1a;
      box-shadow:0 0 8px ${color}80;
      display:flex;align-items:center;justify-content:center;
      color:white;font-size:11px;font-weight:bold;
    ">${symbol}</div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
    className: '',
  })
}

export default function MapView({
  routes,
  selectedIndex,
  hotspots,
  showHotspots,
  origin,
  destination,
  womenSafetyMode,
  communityReports = [],
  onMapClick,
}: Props) {
  const defaultCenter: LatLngExpression = [20.5937, 78.9629]

  return (
    <MapContainer
      center={defaultCenter}
      zoom={5}
      style={{ height: '100%', width: '100%' }}
      className="z-0"
    >
      {/* Dark map tiles */}
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        maxZoom={19}
      />

      <BoundsUpdater routes={routes} />
      <MapClickHandler onClick={onMapClick} />

      {routes.map((route, i) => {
        const isSelected = i === selectedIndex
        const positions = route.geometry as LatLngExpression[]
        const hasSegmentRisks = isSelected && route.segment_risks && route.segment_risks.length > 0

        if (hasSegmentRisks) {
          return (
            <span key={i}>
              {route.segment_risks!.map((seg, j) => (
                <Polyline
                  key={`seg-${i}-${j}`}
                  positions={[seg.start as LatLngExpression, seg.end as LatLngExpression]}
                  pathOptions={{
                    color: riskColor(seg.risk_score),
                    weight: SELECTED_WEIGHT,
                    opacity: 0.9,
                  }}
                >
                  <Popup>
                    <strong>Segment {j + 1}</strong>
                    <br />
                    Risk: <strong>{Math.round(seg.risk_score * 100)}%</strong>
                    {seg.top_risk_factor && (
                      <>
                        <br />
                        Factor: {seg.top_risk_factor}
                      </>
                    )}
                  </Popup>
                </Polyline>
              ))}
              <Polyline
                positions={positions}
                pathOptions={{
                  color: ROUTE_COLORS[i % ROUTE_COLORS.length],
                  weight: 2,
                  opacity: 0.2,
                }}
              >
                <Popup>
                  <strong>Route {i + 1}</strong>
                  <br />
                  Safety Score: <strong>{route.safety_score}/100</strong>
                  <br />
                  {route.distance_km} km &middot; {Math.round(route.duration_minutes)} min
                </Popup>
              </Polyline>
            </span>
          )
        }

        return (
          <Polyline
            key={i}
            positions={positions}
            pathOptions={{
              color: ROUTE_COLORS[i % ROUTE_COLORS.length],
              weight: isSelected ? SELECTED_WEIGHT : UNSELECTED_WEIGHT,
              opacity: isSelected ? 0.9 : UNSELECTED_OPACITY,
              dashArray: isSelected ? undefined : '8 4',
            }}
          >
            <Popup>
              <strong>Route {i + 1}</strong>
              <br />
              Safety Score: <strong>{route.safety_score}/100</strong>
              <br />
              {route.distance_km} km &middot; {Math.round(route.duration_minutes)} min
              <br />
              {route.accident_count_nearby} accidents nearby
            </Popup>
          </Polyline>
        )
      })}

      {origin && (
        <Marker position={origin} icon={originIcon}>
          <Popup>Origin</Popup>
        </Marker>
      )}
      {destination && (
        <Marker position={destination} icon={destIcon}>
          <Popup>Destination</Popup>
        </Marker>
      )}

      {showHotspots &&
        hotspots.map((h, i) => {
          const maxScore = Math.max(...hotspots.map(x => x.weighted_score), 1)
          const intensity = Math.min(h.weighted_score / maxScore, 1)
          const radius = 6 + intensity * 14

          const color =
            h.dominant_severity === 'fatal'
              ? '#ef4444'
              : h.dominant_severity === 'grievous'
              ? '#f97316'
              : '#f59e0b'

          return (
            <CircleMarker
              key={`hotspot-${i}`}
              center={[h.latitude, h.longitude]}
              radius={radius}
              pathOptions={{
                color,
                fillColor: color,
                fillOpacity: 0.4,
                weight: 1,
              }}
            >
              <Popup>
                <strong>Accident Hotspot</strong>
                <br />
                Accidents: {h.accident_count}
                <br />
                Dominant severity: {h.dominant_severity}
              </Popup>
            </CircleMarker>
          )
        })}

      {womenSafetyMode &&
        communityReports.map(report => (
          <Marker
            key={`report-${report.id}`}
            position={[report.latitude, report.longitude]}
            icon={reportIcon(report.report_type)}
          >
            <Popup>
              <div style={{ minWidth: 160 }}>
                <strong>{REPORT_TYPE_LABELS[report.report_type] || report.report_type}</strong>
                <br />
                <span style={{ fontSize: 11, color: '#94a3b8' }}>
                  Severity: {'\u2605'.repeat(report.severity)}{'\u2606'.repeat(5 - report.severity)}
                </span>
                {report.description && (
                  <>
                    <br />
                    <span style={{ fontSize: 11 }}>{report.description}</span>
                  </>
                )}
                <br />
                <span style={{ fontSize: 11, color: '#64748b' }}>
                  {report.upvotes} upvote{report.upvotes !== 1 ? 's' : ''}
                  {report.status === 'verified' && ' \u00B7 \u2713 Verified'}
                </span>
                <br />
                <button
                  onClick={() => upvoteReport(report.id)}
                  style={{
                    marginTop: 4,
                    fontSize: 11,
                    background: 'rgba(229,160,15,0.15)',
                    border: '1px solid rgba(229,160,15,0.3)',
                    borderRadius: 6,
                    padding: '3px 10px',
                    cursor: 'pointer',
                    color: '#e5a00f',
                  }}
                >
                  Upvote
                </button>
              </div>
            </Popup>
          </Marker>
        ))}
    </MapContainer>
  )
}
