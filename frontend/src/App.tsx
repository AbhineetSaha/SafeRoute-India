import { useState, useCallback, useEffect } from 'react'
import ErrorBoundary from './components/ErrorBoundary'
import SearchForm from './components/SearchForm'
import RoutePanel from './components/RoutePanel'
import MapView from './components/MapView'
import WomenSafetyToggle from './components/WomenSafetyToggle'
import SOSButton from './components/SOSButton'
import ReportForm from './components/ReportForm'
import StatsDashboard from './components/StatsDashboard'
import RiskForecast from './components/RiskForecast'
import SafetyCorridorAlert from './components/SafetyCorridorAlert'
import { scoreRoutes, getHotspots, getNearbyReports, getSafetyCorridor } from './services/api'
import type { ScoredRoute, RouteResponse, Hotspot, CommunityReport, RouteFormState, SafetyCorridorResponse } from './types'

type Tab = 'routes' | 'stats'

function friendlyError(e: any): string {
  const status = e?.response?.status
  const detail = e?.response?.data?.detail
  if (detail) return detail
  if (status === 502 || status === 503) return 'Routing server is unreachable. Please try again in a moment.'
  if (status === 404) return 'No routes found between these locations.'
  if (status === 429) return 'Too many requests. Please wait a moment and try again.'
  if (status === 422) return 'Invalid coordinates. Please check your origin and destination.'
  if (e?.code === 'ERR_NETWORK' || e?.message?.includes('Network Error'))
    return 'Network error. Please check your internet connection.'
  return e?.message || 'Failed to fetch routes. Please try again.'
}

function AppContent() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [response, setResponse] = useState<RouteResponse | null>(null)
  const [selectedRouteIndex, setSelectedRouteIndex] = useState(0)
  const [hotspots, setHotspots] = useState<Hotspot[]>([])
  const [showHotspots, setShowHotspots] = useState(false)
  const [origin, setOrigin] = useState<[number, number] | null>(null)
  const [destination, setDestination] = useState<[number, number] | null>(null)

  // Women's safety state
  const [womenSafetyMode, setWomenSafetyMode] = useState(false)
  const [communityReports, setCommunityReports] = useState<CommunityReport[]>([])
  const [showReportForm, setShowReportForm] = useState(false)

  // Track last search params for re-scoring
  const [lastSearch, setLastSearch] = useState<RouteFormState | null>(null)

  // Mobile drawer state
  const [drawerOpen, setDrawerOpen] = useState(true)

  // Tab state
  const [activeTab, setActiveTab] = useState<Tab>('routes')

  // Map click state for setting origin/destination
  const [clickMode, setClickMode] = useState<'origin' | 'destination' | null>(null)
  const [pendingOrigin, setPendingOrigin] = useState<[number, number] | null>(null)
  const [pendingDest, setPendingDest] = useState<[number, number] | null>(null)

  // Safety Corridor state
  const [corridorData, setCorridorData] = useState<SafetyCorridorResponse | null>(null)

  const handleSearch = useCallback(async (form: RouteFormState, womenMode?: boolean) => {
    const oLat = parseFloat(form.originLat)
    const oLon = parseFloat(form.originLon)
    const dLat = parseFloat(form.destLat)
    const dLon = parseFloat(form.destLon)
    const hour = form.departureHour ? parseInt(form.departureHour, 10) : undefined
    const useWomenMode = womenMode ?? womenSafetyMode

    if ([oLat, oLon, dLat, dLon].some(isNaN)) {
      setError('Please enter valid coordinates.')
      return
    }

    setLoading(true)
    setError(null)
    setResponse(null)
    setOrigin([oLat, oLon])
    setDestination([dLat, dLon])
    setLastSearch(form)

    try {
      const [routeResp, hotspotData] = await Promise.all([
        scoreRoutes(oLat, oLon, dLat, dLon, hour, 3, useWomenMode),
        getHotspots((oLat + dLat) / 2, (oLon + dLon) / 2, 50).catch(() => []),
      ])
      setResponse(routeResp)
      setSelectedRouteIndex(routeResp.recommended_index)
      setHotspots(hotspotData)

      // Collapse drawer on mobile after results load
      if (window.innerWidth < 768) setDrawerOpen(false)

      if (useWomenMode) {
        getNearbyReports((oLat + dLat) / 2, (oLon + dLon) / 2, 30, 200)
          .then(setCommunityReports)
          .catch(() => setCommunityReports([]))
      } else {
        setCommunityReports([])
      }
    } catch (e: any) {
      setError(friendlyError(e))
    } finally {
      setLoading(false)
    }
  }, [womenSafetyMode])

  const handleWomenSafetyToggle = useCallback((enabled: boolean) => {
    setWomenSafetyMode(enabled)
    if (!enabled) setCommunityReports([])
    if (lastSearch) handleSearch(lastSearch, enabled)
  }, [lastSearch, handleSearch])

  const handleReportSubmitted = useCallback(() => {
    if (origin && destination && womenSafetyMode) {
      const midLat = (origin[0] + destination[0]) / 2
      const midLon = (origin[1] + destination[1]) / 2
      getNearbyReports(midLat, midLon, 30, 200)
        .then(setCommunityReports)
        .catch(() => {})
    }
  }, [origin, destination, womenSafetyMode])

  const handleMapClick = useCallback((lat: number, lon: number) => {
    if (!pendingOrigin) {
      setPendingOrigin([lat, lon])
      setOrigin([lat, lon])
    } else if (!pendingDest) {
      setPendingDest([lat, lon])
      setDestination([lat, lon])
      // Auto-trigger search
      handleSearch({
        originLat: String(pendingOrigin[0]),
        originLon: String(pendingOrigin[1]),
        destLat: String(lat),
        destLon: String(lon),
        departureHour: '',
      })
      // Reset for next use
      setPendingOrigin(null)
      setPendingDest(null)
    }
  }, [pendingOrigin, pendingDest, handleSearch])

  // Safety Corridor: check when route has segment risks and user has geolocation
  useEffect(() => {
    if (!response) { setCorridorData(null); return }
    const selectedRoute = response.routes[selectedRouteIndex]
    if (!selectedRoute?.segment_risks?.length) { setCorridorData(null); return }

    // Use navigator.geolocation for live position
    if (!navigator.geolocation) return
    const watchId = navigator.geolocation.watchPosition(
      (pos) => {
        getSafetyCorridor(pos.coords.latitude, pos.coords.longitude, selectedRoute.segment_risks!)
          .then(setCorridorData)
          .catch(() => setCorridorData(null))
      },
      () => {
        // Geolocation denied/failed — use route origin as fallback
        if (origin) {
          getSafetyCorridor(origin[0], origin[1], selectedRoute.segment_risks!)
            .then(setCorridorData)
            .catch(() => setCorridorData(null))
        }
      },
      { enableHighAccuracy: false, maximumAge: 30000 }
    )
    return () => navigator.geolocation.clearWatch(watchId)
  }, [response, selectedRouteIndex, origin])

  const tabButton = (tab: Tab, label: string) => (
    <button
      onClick={() => setActiveTab(tab)}
      className={`flex-1 text-sm font-semibold py-2 rounded-lg transition-colors ${
        activeTab === tab ? 'bg-primary text-white' : 'text-gray-500 hover:text-gray-700'
      }`}
    >
      {label}
    </button>
  )

  return (
    <div className="h-screen w-screen flex flex-col md:flex-row overflow-hidden bg-gray-100">
      {/* Desktop sidebar */}
      <aside className="hidden md:flex w-96 shrink-0 flex-col gap-3 p-4 overflow-y-auto z-10">
        {/* Tabs */}
        <div className="bg-white rounded-xl shadow p-1 flex gap-1">
          {tabButton('routes', 'Routes')}
          {tabButton('stats', 'Statistics')}
        </div>

        {activeTab === 'stats' ? (
          <StatsDashboard />
        ) : (
          <>
        {!response && <RiskForecast />}
        <SearchForm onSearch={handleSearch} loading={loading} />
        <WomenSafetyToggle enabled={womenSafetyMode} onToggle={handleWomenSafetyToggle} />

        {response && (
          <div className="bg-white rounded-xl shadow px-4 py-3 flex items-center justify-between">
            <span className="text-sm font-medium text-gray-700">Show accident hotspots</span>
            <button
              onClick={() => setShowHotspots(v => !v)}
              className={`w-11 h-6 rounded-full transition-colors ${
                showHotspots ? 'bg-primary' : 'bg-gray-300'
              } relative`}
            >
              <span
                className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform ${
                  showHotspots ? 'translate-x-5' : ''
                }`}
              />
            </button>
          </div>
        )}

        {womenSafetyMode && (
          <button
            onClick={() => setShowReportForm(true)}
            className="bg-purple-50 border border-purple-200 rounded-xl px-4 py-3 text-sm font-semibold text-purple-700 hover:bg-purple-100 transition-colors flex items-center gap-2"
          >
            Report Unsafe Area
          </button>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700 flex items-start gap-2">
            <span className="shrink-0 mt-0.5">!</span>
            <div>
              <p className="font-semibold mb-0.5">Route scoring failed</p>
              <p>{error}</p>
            </div>
          </div>
        )}

        {response && (
          <RoutePanel
            routes={response.routes}
            recommended={response.recommended_index}
            selectedIndex={selectedRouteIndex}
            onSelect={setSelectedRouteIndex}
            originAddress={response.origin_address}
            destAddress={response.destination_address}
            coverageNote={response.data_coverage_note}
            womenSafetyMode={womenSafetyMode}
            departureHour={lastSearch?.departureHour ? parseInt(lastSearch.departureHour, 10) : null}
            originCoords={origin}
            destCoords={destination}
          />
        )}
          </>
        )}
      </aside>

      {/* Map */}
      <main className="flex-1 relative">
        <MapView
          routes={response?.routes ?? []}
          selectedIndex={selectedRouteIndex}
          hotspots={hotspots}
          showHotspots={showHotspots}
          origin={origin}
          destination={destination}
          womenSafetyMode={womenSafetyMode}
          communityReports={communityReports}
          onMapClick={handleMapClick}
        />

        {womenSafetyMode && <SOSButton womenSafetyMode />}

        {/* Safety Corridor Alert */}
        {corridorData && !corridorData.is_currently_safe && (
          <SafetyCorridorAlert corridor={corridorData} />
        )}

        {/* Map click hint */}
        {!response && !loading && (
          <div className="absolute top-4 left-1/2 -translate-x-1/2 z-20 bg-white/90 backdrop-blur rounded-full px-4 py-2 shadow-lg text-xs text-gray-600 hidden md:block">
            {!pendingOrigin
              ? 'Click the map to set origin, or use the search form'
              : 'Click the map to set destination'}
          </div>
        )}

        {showReportForm && (
          <div className="absolute inset-0 bg-black/30 flex items-center justify-center z-40">
            <ReportForm
              onClose={() => setShowReportForm(false)}
              mapCenter={origin}
              onReportSubmitted={handleReportSubmitted}
            />
          </div>
        )}

        {/* Loading overlay */}
        {loading && (
          <div className="absolute inset-0 bg-black/20 flex items-center justify-center z-50">
            <div className="bg-white rounded-2xl p-6 flex flex-col items-center gap-3 shadow-xl">
              <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
              <p className="text-sm font-medium text-gray-700">Scoring routes...</p>
            </div>
          </div>
        )}

        {/* Legend */}
        {response && (
          <div className="absolute bottom-4 md:bottom-4 right-4 bg-white rounded-xl shadow-lg p-3 z-20 text-xs hidden md:block">
            <p className="font-semibold text-gray-700 mb-2">Safety Score</p>
            {[
              { label: '75-100  Low risk', color: '#057a55' },
              { label: '50-74  Moderate', color: '#d97706' },
              { label: '25-49  High risk', color: '#ea580c' },
              { label: '0-24   Very high', color: '#dc2626' },
            ].map(({ label, color }) => (
              <div key={label} className="flex items-center gap-2 mb-1">
                <div className="w-3 h-3 rounded-full shrink-0" style={{ backgroundColor: color }} />
                <span className="text-gray-600">{label}</span>
              </div>
            ))}
          </div>
        )}

        {/* Mobile: floating search button */}
        <button
          onClick={() => setDrawerOpen(v => !v)}
          className="md:hidden absolute top-4 left-4 z-30 bg-white shadow-lg rounded-full px-4 py-2.5 text-sm font-semibold text-gray-700 flex items-center gap-2"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          {response ? 'Routes' : 'Search'}
        </button>
      </main>

      {/* Mobile bottom drawer */}
      <div
        className={`md:hidden fixed inset-x-0 bottom-0 z-30 transition-transform duration-300 ease-in-out ${
          drawerOpen ? 'translate-y-0' : 'translate-y-[calc(100%-3rem)]'
        }`}
      >
        {/* Drawer handle */}
        <div
          className="flex justify-center py-2 cursor-pointer"
          onClick={() => setDrawerOpen(v => !v)}
        >
          <div className="w-10 h-1.5 bg-gray-300 rounded-full" />
        </div>

        <div className="bg-gray-100 rounded-t-2xl shadow-[0_-4px_20px_rgba(0,0,0,0.15)] max-h-[75vh] overflow-y-auto p-4 flex flex-col gap-3">
          {!response && <RiskForecast />}
          <SearchForm onSearch={handleSearch} loading={loading} />
          <WomenSafetyToggle enabled={womenSafetyMode} onToggle={handleWomenSafetyToggle} />

          {response && (
            <div className="bg-white rounded-xl shadow px-4 py-3 flex items-center justify-between">
              <span className="text-sm font-medium text-gray-700">Show accident hotspots</span>
              <button
                onClick={() => setShowHotspots(v => !v)}
                className={`w-11 h-6 rounded-full transition-colors ${
                  showHotspots ? 'bg-primary' : 'bg-gray-300'
                } relative`}
              >
                <span
                  className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform ${
                    showHotspots ? 'translate-x-5' : ''
                  }`}
                />
              </button>
            </div>
          )}

          {womenSafetyMode && (
            <button
              onClick={() => setShowReportForm(true)}
              className="bg-purple-50 border border-purple-200 rounded-xl px-4 py-3 text-sm font-semibold text-purple-700 hover:bg-purple-100 transition-colors flex items-center gap-2"
            >
              Report Unsafe Area
            </button>
          )}

          {error && (
            <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700 flex items-start gap-2">
              <span className="shrink-0 mt-0.5">!</span>
              <div>
                <p className="font-semibold mb-0.5">Route scoring failed</p>
                <p>{error}</p>
              </div>
            </div>
          )}

          {response && (
            <RoutePanel
              routes={response.routes}
              recommended={response.recommended_index}
              selectedIndex={selectedRouteIndex}
              onSelect={setSelectedRouteIndex}
              originAddress={response.origin_address}
              destAddress={response.destination_address}
              coverageNote={response.data_coverage_note}
              womenSafetyMode={womenSafetyMode}
              departureHour={lastSearch?.departureHour ? parseInt(lastSearch.departureHour, 10) : null}
              originCoords={origin}
              destCoords={destination}
            />
          )}
        </div>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <ErrorBoundary>
      <AppContent />
    </ErrorBoundary>
  )
}
