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
        } finally {
          setLoading(false)
        }
      },
      () => setLoading(false),
      { enableHighAccuracy: true, timeout: 5000 }
    )
  }, [womenSafetyMode])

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
      {expanded && (
        <div className="flex flex-col gap-2 animate-slide-up">
          {/* Nearby facility info card */}
          {context && (context.nearest_police || context.nearest_hospital) && (
            <div className="glass-panel rounded-xl p-3.5 max-w-[260px] text-xs shadow-panel">
              <p className="font-display font-bold text-white/80 mb-2 text-[10px] uppercase tracking-wider">Nearby Help</p>
              {context.nearest_police && (
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="text-blue-400 text-xs">&#x1F694;</span>
                  <span className="text-white/50">
                    {context.nearest_police.name || 'Police Station'} &mdash;{' '}
                    <span className="font-semibold text-white/70">
                      {context.nearest_police.distance_m < 1000
                        ? `${Math.round(context.nearest_police.distance_m)}m`
                        : `${(context.nearest_police.distance_m / 1000).toFixed(1)}km`}
                    </span>
                  </span>
                </div>
              )}
              {context.nearest_hospital && (
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="text-danger-400 text-xs">&#x1F3E5;</span>
                  <span className="text-white/50">
                    {context.nearest_hospital.name || 'Hospital'} &mdash;{' '}
                    <span className="font-semibold text-white/70">
                      {context.nearest_hospital.distance_m < 1000
                        ? `${Math.round(context.nearest_hospital.distance_m)}m`
                        : `${(context.nearest_hospital.distance_m / 1000).toFixed(1)}km`}
                    </span>
                  </span>
                </div>
              )}
              {context.accident_profile && (
                <p className="text-white/25 mt-1 leading-snug">{context.accident_profile}</p>
              )}
              {context.known_hazards.length > 0 && (
                <p className="text-orange-400 mt-1 font-semibold">
                  {context.known_hazards.length} active report{context.known_hazards.length > 1 ? 's' : ''} nearby
                </p>
              )}
            </div>
          )}

          {loading && (
            <div className="glass-panel rounded-full px-3 py-2 text-xs text-white/30 shadow-panel">
              Fetching nearby help...
            </div>
          )}

          <button
            onClick={shareLocation}
            className="flex items-center gap-2 glass-panel rounded-full pl-3 pr-4 py-2 text-xs font-display font-semibold text-white/70 hover:text-white hover:bg-white/10 transition-all shadow-panel"
          >
            <span className="w-7 h-7 rounded-full bg-blue-500/20 flex items-center justify-center text-blue-400 text-sm">
              &#x1F4CD;
            </span>
            {copied ? 'Copied!' : context ? 'Share Emergency Brief' : 'Share Location'}
          </button>

          {context && (
            <button
              onClick={() => {
                navigator.clipboard.writeText(context.shareable_message).then(() => {
                  setCopied(true)
                  setTimeout(() => setCopied(false), 2000)
                })
              }}
              className="flex items-center gap-2 glass-panel rounded-full pl-3 pr-4 py-2 text-xs font-display font-semibold text-white/70 hover:text-white hover:bg-white/10 transition-all shadow-panel"
            >
              <span className="w-7 h-7 rounded-full bg-white/10 flex items-center justify-center text-white/60 text-sm">
                &#x1F4CB;
              </span>
              Copy Emergency Brief
            </button>
          )}

          <a
            href="tel:1091"
            className="flex items-center gap-2 glass-panel rounded-full pl-3 pr-4 py-2 text-xs font-display font-semibold text-white/70 hover:text-purple-300 hover:bg-purple-500/10 transition-all shadow-panel"
          >
            <span className="w-7 h-7 rounded-full bg-purple-500/20 flex items-center justify-center text-purple-400 text-sm">
              &#x1F4DE;
            </span>
            1091 &mdash; Women Helpline
          </a>

          <a
            href="tel:112"
            className="flex items-center gap-2 glass-panel rounded-full pl-3 pr-4 py-2 text-xs font-display font-semibold text-white/70 hover:text-danger-300 hover:bg-danger-500/10 transition-all shadow-panel"
          >
            <span className="w-7 h-7 rounded-full bg-danger-500/20 flex items-center justify-center text-danger-400 text-sm">
              &#x1F6A8;
            </span>
            112 &mdash; Emergency
          </a>
        </div>
      )}

      {/* Main SOS button */}
      <button
        onClick={() => setExpanded(v => !v)}
        className={`w-14 h-14 rounded-full flex items-center justify-center text-white font-display font-extrabold text-sm transition-all ${
          expanded
            ? 'bg-white/10 backdrop-blur-sm border border-white/10 rotate-45 scale-95'
            : 'bg-danger-600 hover:bg-danger-500 animate-pulse-ring shadow-glow-danger'
        }`}
        title="SOS Emergency"
      >
        {expanded ? '\u2715' : 'SOS'}
      </button>
    </div>
  )
}
