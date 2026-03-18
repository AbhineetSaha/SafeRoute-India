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

// Fix default marker icons (broken in Vite/webpack bundling)
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'

delete (L.Icon.Default.prototype as any)._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
})

const ROUTE_COLORS = ['#1a56db', '#9061f9', '#0e9f6e']
const SELECTED_WEIGHT = 6
const UNSELECTED_WEIGHT = 3
const UNSELECTED_OPACITY = 0.4

/** Interpolate between green (safe) and red (dangerous) based on risk 0-1 */
function riskColor(risk: number): string {
  const r = Math.round(34 + risk * (220 - 34))   // 34 → 220
  const g = Math.round(197 + risk * (38 - 197))   // 197 → 38
  const b = Math.round(94 + risk * (38 - 94))     // 94 → 38
  return `rgb(${r},${g},${b})`
}

// Fit map to bounds when routes change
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
  harassment: '#dc2626',
  poor_lighting: '#d97706',
  unsafe_area: '#ea580c',
  stalking: '#dc2626',
  unsafe_transport: '#9333ea',
  positive_safe_area: '#057a55',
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
  html: `<div style="background:#057a55;width:14px;height:14px;border-radius:50%;border:2px solid white;box-shadow:0 1px 4px rgba(0,0,0,.4)"></div>`,
  iconSize: [14, 14],
  className: '',
})
const destIcon = L.divIcon({
  html: `<div style="background:#e02424;width:14px;height:14px;border-radius:50%;border:2px solid white;box-shadow:0 1px 4px rgba(0,0,0,.4)"></div>`,
  iconSize: [14, 14],
  className: '',
})

function reportIcon(reportType: string) {
  const color = REPORT_TYPE_COLORS[reportType] || '#6b7280'
  const isSafe = reportType === 'positive_safe_area'
  const symbol = isSafe ? '✓' : '⚠'
  return L.divIcon({
    html: `<div style="
      background:${color};
      width:24px;height:24px;
      border-radius:50%;
      border:2px solid white;
      box-shadow:0 1px 4px rgba(0,0,0,.4);
      display:flex;align-items:center;justify-content:center;
      color:white;font-size:12px;font-weight:bold;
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
  // India centre
  const defaultCenter: LatLngExpression = [20.5937, 78.9629]

  return (
    <MapContainer
      center={defaultCenter}
      zoom={5}
      style={{ height: '100%', width: '100%' }}
      className="z-0"
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        maxZoom={19}
      />

      <BoundsUpdater routes={routes} />
      <MapClickHandler onClick={onMapClick} />

      {/* Routes — draw unselected first, then selected on top */}
      {routes.map((route, i) => {
        const isSelected = i === selectedIndex
        const positions = route.geometry as LatLngExpression[]
        const hasSegmentRisks = isSelected && route.segment_risks && route.segment_risks.length > 0

        if (hasSegmentRisks) {
          // Render selected route as color-coded segments (green → red)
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
              {/* Thin base polyline for continuity between segments */}
              <Polyline
                positions={positions}
                pathOptions={{
                  color: ROUTE_COLORS[i % ROUTE_COLORS.length],
                  weight: 2,
                  opacity: 0.3,
                }}
              >
                <Popup>
                  <strong>Route {i + 1}</strong>
                  <br />
                  Safety Score: <strong>{route.safety_score}/100</strong>
                  <br />
                  {route.distance_km} km · {Math.round(route.duration_minutes)} min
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
              {route.distance_km} km · {Math.round(route.duration_minutes)} min
              <br />
              {route.accident_count_nearby} accidents nearby
            </Popup>
          </Polyline>
        )
      })}

      {/* Origin / destination markers */}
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

      {/* Accident hotspot circles */}
      {showHotspots &&
        hotspots.map((h, i) => {
          const maxScore = Math.max(...hotspots.map(x => x.weighted_score), 1)
          const intensity = Math.min(h.weighted_score / maxScore, 1)
          const radius = 6 + intensity * 14

          const color =
            h.dominant_severity === 'fatal'
              ? '#dc2626'
              : h.dominant_severity === 'grievous'
              ? '#ea580c'
              : '#d97706'

          return (
            <CircleMarker
              key={`hotspot-${i}`}
              center={[h.latitude, h.longitude]}
              radius={radius}
              pathOptions={{
                color,
                fillColor: color,
                fillOpacity: 0.5,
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

      {/* Community reports (women's safety mode) */}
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
                <span style={{ fontSize: 11, color: '#666' }}>
                  Severity: {'★'.repeat(report.severity)}{'☆'.repeat(5 - report.severity)}
                </span>
                {report.description && (
                  <>
                    <br />
                    <span style={{ fontSize: 11 }}>{report.description}</span>
                  </>
                )}
                <br />
                <span style={{ fontSize: 11, color: '#888' }}>
                  {report.upvotes} upvote{report.upvotes !== 1 ? 's' : ''}
                  {report.status === 'verified' && ' · ✓ Verified'}
                </span>
                <br />
                <button
                  onClick={() => upvoteReport(report.id)}
                  style={{
                    marginTop: 4,
                    fontSize: 11,
                    background: '#f3f4f6',
                    border: '1px solid #d1d5db',
                    borderRadius: 4,
                    padding: '2px 8px',
                    cursor: 'pointer',
                  }}
                >
                  👍 Upvote
                </button>
              </div>
            </Popup>
          </Marker>
        ))}
    </MapContainer>
  )
}
