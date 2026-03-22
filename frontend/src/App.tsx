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
import type { ScoredRoute, RouteResponse, Hotspot, CommunityReport, RouteFormState, SafetyCorridorResponse, RecommendationExplanation } from './types'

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

  const [womenSafetyMode, setWomenSafetyMode] = useState(false)
  const [communityReports, setCommunityReports] = useState<CommunityReport[]>([])
  const [showReportForm, setShowReportForm] = useState(false)

  const [lastSearch, setLastSearch] = useState<RouteFormState | null>(null)
  const [drawerOpen, setDrawerOpen] = useState(true)
  const [activeTab, setActiveTab] = useState<Tab>('routes')

  const [clickMode, setClickMode] = useState<'origin' | 'destination' | null>(null)
  const [pendingOrigin, setPendingOrigin] = useState<[number, number] | null>(null)
  const [pendingDest, setPendingDest] = useState<[number, number] | null>(null)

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
      handleSearch({
        originLat: String(pendingOrigin[0]),
        originLon: String(pendingOrigin[1]),
        destLat: String(lat),
        destLon: String(lon),
        departureHour: '',
      })
      setPendingOrigin(null)
      setPendingDest(null)
    }
  }, [pendingOrigin, pendingDest, handleSearch])

  useEffect(() => {
    if (!response) { setCorridorData(null); return }
    const selectedRoute = response.routes[selectedRouteIndex]
    if (!selectedRoute?.segment_risks?.length) { setCorridorData(null); return }

    if (!navigator.geolocation) return
    const watchId = navigator.geolocation.watchPosition(
      (pos) => {
        getSafetyCorridor(pos.coords.latitude, pos.coords.longitude, selectedRoute.segment_risks!)
          .then(setCorridorData)
          .catch(() => setCorridorData(null))
      },
      () => {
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

  const sidebarContent = (
    <div className="stagger-children flex flex-col gap-3">
      {/* Tab pills */}
      <div className="glass-panel-lighter rounded-xl p-1 flex gap-1">
        {(['routes', 'stats'] as Tab[]).map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`flex-1 text-xs font-display font-semibold py-2 rounded-lg transition-all duration-200 ${
              activeTab === tab
                ? 'bg-amber-500/20 text-amber-400 shadow-inner'
                : 'text-white/40 hover:text-white/60'
            }`}
          >
            {tab === 'routes' ? 'Routes' : 'Statistics'}
          </button>
        ))}
      </div>

      {activeTab === 'stats' ? (
        <StatsDashboard />
      ) : (
        <>
          {!response && <RiskForecast />}
          <SearchForm onSearch={handleSearch} loading={loading} />
          <WomenSafetyToggle enabled={womenSafetyMode} onToggle={handleWomenSafetyToggle} />

          {response && (
            <div className="glass-panel-lighter rounded-xl px-4 py-3 flex items-center justify-between">
              <span className="text-xs font-medium text-white/60">Accident hotspots</span>
              <button
                onClick={() => setShowHotspots(v => !v)}
                className={`w-10 h-5 rounded-full transition-all duration-300 ${
                  showHotspots ? 'bg-amber-500' : 'bg-white/10'
                } relative`}
              >
                <span
                  className={`absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform duration-300 ${
                    showHotspots ? 'translate-x-5' : ''
                  }`}
                />
              </button>
            </div>
          )}

          {womenSafetyMode && (
            <button
              onClick={() => setShowReportForm(true)}
              className="glass-panel-lighter rounded-xl px-4 py-3 text-xs font-display font-semibold text-purple-300 hover:text-purple-200 hover:bg-purple-500/10 transition-all flex items-center gap-2 border border-purple-500/20"
            >
              <span className="w-5 h-5 rounded-full bg-purple-500/20 flex items-center justify-center text-[10px]">+</span>
              Report Unsafe Area
            </button>
          )}

          {error && (
            <div className="rounded-xl p-4 text-xs bg-danger-500/10 border border-danger-500/20 text-danger-400 flex items-start gap-2 animate-slide-up">
              <svg className="w-4 h-4 shrink-0 mt-0.5" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
              <div>
                <p className="font-display font-semibold mb-0.5">Route scoring failed</p>
                <p className="text-danger-300/80">{error}</p>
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
              recommendationExplanation={response.recommendation_explanation}
            />
          )}
        </>
      )}
    </div>
  )

  return (
    <div className="h-screen w-screen flex flex-col md:flex-row overflow-hidden bg-navy-900 bg-topo-pattern relative grain">
      {/* Desktop sidebar */}
      <aside className="hidden md:flex w-[400px] shrink-0 flex-col gap-3 p-4 overflow-y-auto z-10 relative">
        {/* Brand header */}
        <div className="flex items-center gap-3 mb-1">
          <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-amber-400 to-amber-600 flex items-center justify-center shadow-glow-amber">
            <svg className="w-5 h-5 text-navy-900" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M2.166 4.999A11.954 11.954 0 0010 1.944 11.954 11.954 0 0017.834 5C17.944 5.328 18 5.662 18 6c0 5.225-3.34 9.67-8 11.317C5.34 15.67 2 11.225 2 6c0-.338.056-.672.166-1.001z" clipRule="evenodd" />
            </svg>
          </div>
          <div>
            <h1 className="font-display font-bold text-lg text-white tracking-tight leading-none">SafeRoute</h1>
            <p className="text-[10px] text-amber-400/60 font-display font-medium tracking-widest uppercase">India</p>
          </div>
        </div>

        {sidebarContent}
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

        {corridorData && !corridorData.is_currently_safe && (
          <SafetyCorridorAlert corridor={corridorData} />
        )}

        {/* Map click hint */}
        {!response && !loading && (
          <div className="absolute top-4 left-1/2 -translate-x-1/2 z-20 glass-panel rounded-full px-5 py-2.5 text-xs text-white/50 font-display hidden md:flex items-center gap-2 animate-fade-in">
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
            {!pendingOrigin
              ? 'Click the map to set origin, or use the search form'
              : 'Click the map to set destination'}
          </div>
        )}

        {showReportForm && (
          <div className="absolute inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-40">
            <ReportForm
              onClose={() => setShowReportForm(false)}
              mapCenter={origin}
              onReportSubmitted={handleReportSubmitted}
            />
          </div>
        )}

        {/* Loading overlay */}
        {loading && (
          <div className="absolute inset-0 bg-navy-900/60 backdrop-blur-sm flex items-center justify-center z-50">
            <div className="glass-panel rounded-2xl p-8 flex flex-col items-center gap-4 shadow-panel animate-fade-in">
              <div className="relative">
                <div className="w-12 h-12 border-2 border-amber-500/30 rounded-full" />
                <div className="absolute inset-0 w-12 h-12 border-2 border-amber-400 border-t-transparent rounded-full animate-spin" />
              </div>
              <p className="text-sm font-display font-medium text-white/70">Scoring routes...</p>
            </div>
          </div>
        )}

        {/* Legend */}
        {response && (
          <div className="absolute bottom-4 md:bottom-4 right-4 glass-panel rounded-xl p-3 z-20 text-xs hidden md:block animate-slide-up">
            <p className="font-display font-semibold text-white/70 mb-2 text-[10px] uppercase tracking-wider">Safety Scale</p>
            {[
              { label: '75-100  Low risk', color: '#10b981' },
              { label: '50-74   Moderate', color: '#f59e0b' },
              { label: '25-49   High risk', color: '#f97316' },
              { label: '0-24    Very high', color: '#ef4444' },
            ].map(({ label, color }) => (
              <div key={label} className="flex items-center gap-2 mb-1">
                <div className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: color, boxShadow: `0 0 6px ${color}40` }} />
                <span className="text-white/50">{label}</span>
              </div>
            ))}
          </div>
        )}

        {/* Mobile: floating search button */}
        <button
          onClick={() => setDrawerOpen(v => !v)}
          className="md:hidden absolute top-4 left-4 z-30 glass-panel rounded-full px-4 py-2.5 text-xs font-display font-semibold text-amber-400 flex items-center gap-2 shadow-panel"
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
        <div
          className="flex justify-center py-2 cursor-pointer"
          onClick={() => setDrawerOpen(v => !v)}
        >
          <div className="w-10 h-1 bg-white/20 rounded-full" />
        </div>

        <div className="bg-navy-900/95 backdrop-blur-xl rounded-t-2xl shadow-panel border-t border-white/5 max-h-[75vh] overflow-y-auto p-4">
          {sidebarContent}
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
