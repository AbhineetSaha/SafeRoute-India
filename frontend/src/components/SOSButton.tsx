import { useState, useEffect, useCallback } from 'react'
import { getSOSContext } from '../services/api'
import type { SOSContext } from '../services/api'

type Props = {
  womenSafetyMode?: boolean
}

export default function SOSButton({ womenSafetyMode = false }: Props) {
  const [expanded, setExpanded] = useState(false)
  const [context, setContext] = useState<SOSContext | null>(null)
  const [loading, setLoading] = useState(false)
  const [copied, setCopied] = useState(false)

  const fetchContext = useCallback(async () => {
    if (!navigator.geolocation) return
    setLoading(true)
    navigator.geolocation.getCurrentPosition(
      async pos => {
        try {
          const ctx = await getSOSContext(
            pos.coords.latitude,
            pos.coords.longitude,
            womenSafetyMode
          )
          setContext(ctx)
        } catch {
          // Silently fail — SOS must never be blocked
        } finally {
          setLoading(false)
        }
      },
      () => setLoading(false),
      { enableHighAccuracy: true, timeout: 5000 }
    )
  }, [womenSafetyMode])

  // Fetch context when SOS is expanded
  useEffect(() => {
    if (expanded) {
      fetchContext()
    } else {
      setContext(null)
      setCopied(false)
    }
  }, [expanded, fetchContext])

  function shareLocation() {
    const message = context?.shareable_message
    if (message) {
      if (navigator.share) {
        navigator.share({ title: 'Emergency - My Location', text: message }).catch(() => {})
      } else {
        navigator.clipboard.writeText(message).then(() => {
          setCopied(true)
          setTimeout(() => setCopied(false), 2000)
        })
      }
      return
    }

    // Fallback to bare GPS if context unavailable
    if (!navigator.geolocation) {
      alert('Geolocation is not supported by your browser.')
      return
    }
    navigator.geolocation.getCurrentPosition(
      pos => {
        const { latitude, longitude } = pos.coords
        const url = `https://maps.google.com/?q=${latitude},${longitude}`
        const text = `I need help! My current location: ${url}`
        if (navigator.share) {
          navigator.share({ title: 'My Location', text, url }).catch(() => {})
        } else {
          navigator.clipboard.writeText(text).then(() => {
            alert('Location link copied to clipboard!')
          })
        }
      },
      () => alert('Unable to access your location. Please enable GPS.'),
      { enableHighAccuracy: true, timeout: 8000 }
    )
  }

  return (
    <div className="absolute bottom-20 right-4 z-30 flex flex-col items-end gap-2">
      {/* Speed-dial options */}
      {expanded && (
        <div className="flex flex-col gap-2 animate-in slide-in-from-bottom-2">
          {/* Nearby facility info card */}
          {context && (context.nearest_police || context.nearest_hospital) && (
            <div className="bg-white shadow-lg rounded-xl p-3 max-w-[260px] text-xs">
              <p className="font-bold text-gray-800 mb-1.5">Nearby Help</p>
              {context.nearest_police && (
                <div className="flex items-center gap-1.5 mb-1">
                  <span className="text-blue-600 font-bold">🚔</span>
                  <span className="text-gray-600">
                    {context.nearest_police.name || 'Police Station'} —{' '}
                    <span className="font-semibold">
                      {context.nearest_police.distance_m < 1000
                        ? `${Math.round(context.nearest_police.distance_m)}m`
                        : `${(context.nearest_police.distance_m / 1000).toFixed(1)}km`}
                    </span>
                  </span>
                </div>
              )}
              {context.nearest_hospital && (
                <div className="flex items-center gap-1.5 mb-1">
                  <span className="text-red-500 font-bold">🏥</span>
                  <span className="text-gray-600">
                    {context.nearest_hospital.name || 'Hospital'} —{' '}
                    <span className="font-semibold">
                      {context.nearest_hospital.distance_m < 1000
                        ? `${Math.round(context.nearest_hospital.distance_m)}m`
                        : `${(context.nearest_hospital.distance_m / 1000).toFixed(1)}km`}
                    </span>
                  </span>
                </div>
              )}
              {context.accident_profile && (
                <p className="text-gray-400 mt-1 leading-snug">{context.accident_profile}</p>
              )}
              {context.known_hazards.length > 0 && (
                <p className="text-orange-600 mt-1 font-semibold">
                  {context.known_hazards.length} active safety report{context.known_hazards.length > 1 ? 's' : ''} nearby
                </p>
              )}
            </div>
          )}

          {loading && (
            <div className="bg-white shadow-lg rounded-full px-3 py-2 text-xs text-gray-400">
              Fetching nearby help...
            </div>
          )}

          {/* Share enriched location */}
          <button
            onClick={shareLocation}
            className="flex items-center gap-2 bg-white shadow-lg rounded-full pl-3 pr-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50 transition-colors"
          >
            <span className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center text-white text-base">
              📍
            </span>
            {copied ? 'Copied!' : context ? 'Share Emergency Brief' : 'Share Location'}
          </button>

          {/* Copy full brief */}
          {context && (
            <button
              onClick={() => {
                navigator.clipboard.writeText(context.shareable_message).then(() => {
                  setCopied(true)
                  setTimeout(() => setCopied(false), 2000)
                })
              }}
              className="flex items-center gap-2 bg-white shadow-lg rounded-full pl-3 pr-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <span className="w-8 h-8 rounded-full bg-gray-500 flex items-center justify-center text-white text-base">
                📋
              </span>
              Copy Emergency Brief
            </button>
          )}

          {/* Women Helpline 1091 */}
          <a
            href="tel:1091"
            className="flex items-center gap-2 bg-white shadow-lg rounded-full pl-3 pr-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50 transition-colors"
          >
            <span className="w-8 h-8 rounded-full bg-purple-500 flex items-center justify-center text-white text-base">
              📞
            </span>
            1091 — Women Helpline
          </a>

          {/* Emergency 112 */}
          <a
            href="tel:112"
            className="flex items-center gap-2 bg-white shadow-lg rounded-full pl-3 pr-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50 transition-colors"
          >
            <span className="w-8 h-8 rounded-full bg-red-600 flex items-center justify-center text-white text-base">
              🚨
            </span>
            112 — Emergency
          </a>
        </div>
      )}

      {/* Main SOS button */}
      <button
        onClick={() => setExpanded(v => !v)}
        className={`w-14 h-14 rounded-full shadow-2xl flex items-center justify-center text-white font-extrabold text-lg transition-all ${
          expanded
            ? 'bg-gray-600 rotate-45 scale-95'
            : 'bg-red-600 hover:bg-red-700 animate-pulse hover:animate-none'
        }`}
        title="SOS Emergency"
      >
        {expanded ? '✕' : 'SOS'}
      </button>
    </div>
  )
}
