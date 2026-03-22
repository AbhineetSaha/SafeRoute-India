import React, { useState, useRef, useEffect, useCallback } from 'react'
import type { RouteFormState } from '../types'
import AboutModal from './AboutModal'

type Props = {
  onSearch: (form: RouteFormState) => void
  loading: boolean
}

type NominatimResult = {
  display_name: string
  lat: string
  lon: string
}

const PRESETS = [
  { label: 'Delhi \u2192 Gurgaon', origin: [28.6139, 77.2090], dest: [28.4595, 77.0266], originName: 'New Delhi', destName: 'Gurgaon' },
  { label: 'Mumbai \u2192 Pune', origin: [19.0760, 72.8777], dest: [18.5204, 73.8567], originName: 'Mumbai', destName: 'Pune' },
  { label: 'Bengaluru \u2192 Mysuru', origin: [12.9716, 77.5946], dest: [12.2958, 76.6394], originName: 'Bengaluru', destName: 'Mysuru' },
  { label: 'Chennai \u2192 Vellore', origin: [13.0827, 80.2707], dest: [12.9165, 79.1325], originName: 'Chennai', destName: 'Vellore' },
  { label: 'Hyderabad \u2192 Warangal', origin: [17.3850, 78.4867], dest: [17.9689, 79.5941], originName: 'Hyderabad', destName: 'Warangal' },
]

function useDebounce<T>(value: T, delay: number): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(timer)
  }, [value, delay])
  return debounced
}

async function searchNominatim(query: string): Promise<NominatimResult[]> {
  if (query.length < 3) return []
  const params = new URLSearchParams({
    q: query,
    format: 'json',
    countrycodes: 'in',
    limit: '5',
    addressdetails: '0',
  })
  const res = await fetch(`https://nominatim.openstreetmap.org/search?${params}`, {
    headers: { 'Accept-Language': 'en' },
  })
  if (!res.ok) return []
  return res.json()
}

type PlaceInputProps = {
  label: string
  placeholder: string
  value: string
  onChange: (text: string) => void
  onSelect: (name: string, lat: string, lon: string) => void
  variant: 'origin' | 'destination'
}

function PlaceInput({ label, placeholder, value, onChange, onSelect, variant }: PlaceInputProps) {
  const [suggestions, setSuggestions] = useState<NominatimResult[]>([])
  const [showDropdown, setShowDropdown] = useState(false)
  const [loading, setLoading] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)
  const debouncedQuery = useDebounce(value, 400)

  useEffect(() => {
    if (debouncedQuery.length < 3) {
      setSuggestions([])
      return
    }
    let cancelled = false
    setLoading(true)
    searchNominatim(debouncedQuery).then(results => {
      if (!cancelled) {
        setSuggestions(results)
        setShowDropdown(results.length > 0)
        setLoading(false)
      }
    }).catch(() => {
      if (!cancelled) setLoading(false)
    })
    return () => { cancelled = true }
  }, [debouncedQuery])

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setShowDropdown(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const dotColor = variant === 'origin' ? 'bg-safe-400' : 'bg-danger-400'
  const dotGlow = variant === 'origin' ? 'shadow-[0_0_6px_rgba(52,211,153,0.5)]' : 'shadow-[0_0_6px_rgba(248,113,113,0.5)]'
  const labelColor = variant === 'origin' ? 'text-safe-400' : 'text-danger-400'

  return (
    <div ref={containerRef} className="relative">
      <div className="flex items-center gap-2.5 mb-1.5">
        <div className={`w-2 h-2 rounded-full ${dotColor} ${dotGlow}`} />
        <p className={`text-[10px] font-display font-semibold uppercase tracking-wider ${labelColor}`}>{label}</p>
      </div>
      <input
        className="w-full bg-white/5 border border-white/8 rounded-lg px-3 py-2.5 text-sm text-white placeholder-white/25 focus:outline-none focus:border-amber-500/50 focus:bg-white/8 transition-all font-body"
        type="text"
        placeholder={placeholder}
        value={value}
        onChange={e => {
          onChange(e.target.value)
          setShowDropdown(true)
        }}
        onFocus={() => suggestions.length > 0 && setShowDropdown(true)}
      />
      {loading && (
        <div className="absolute right-3 top-[2.4rem]">
          <div className="w-3.5 h-3.5 border-2 border-white/20 border-t-amber-400 rounded-full animate-spin" />
        </div>
      )}
      {showDropdown && suggestions.length > 0 && (
        <ul className="absolute left-0 right-0 top-full mt-1 glass-panel rounded-lg shadow-panel z-50 max-h-48 overflow-y-auto">
          {suggestions.map((s, i) => (
            <li
              key={`${s.lat}-${s.lon}-${i}`}
              className="px-3 py-2.5 text-xs text-white/70 hover:bg-amber-500/10 hover:text-amber-300 cursor-pointer border-b border-white/5 last:border-0 transition-colors"
              onMouseDown={() => {
                onSelect(s.display_name, s.lat, s.lon)
                setShowDropdown(false)
              }}
            >
              <span className="line-clamp-2">{s.display_name}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default function SearchForm({ onSearch, loading }: Props) {
  const [showAbout, setShowAbout] = useState(false)
  const [originText, setOriginText] = useState('')
  const [destText, setDestText] = useState('')
  const [originCoords, setOriginCoords] = useState<{ lat: string; lon: string } | null>(null)
  const [destCoords, setDestCoords] = useState<{ lat: string; lon: string } | null>(null)
  const [departureHour, setDepartureHour] = useState('')

  function applyPreset(p: typeof PRESETS[0]) {
    setOriginText(p.originName)
    setDestText(p.destName)
    setOriginCoords({ lat: String(p.origin[0]), lon: String(p.origin[1]) })
    setDestCoords({ lat: String(p.dest[0]), lon: String(p.dest[1]) })
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!originCoords || !destCoords) return
    onSearch({
      originLat: originCoords.lat,
      originLon: originCoords.lon,
      destLat: destCoords.lat,
      destLon: destCoords.lon,
      departureHour,
    })
  }

  const canSubmit = originCoords && destCoords && !loading

  return (
    <div className="glass-panel rounded-2xl p-5 flex flex-col gap-4">
      {/* Header row */}
      <div className="flex items-center justify-between">
        <p className="text-[10px] font-display font-medium text-white/30 uppercase tracking-widest">Route Planner</p>
        <button
          type="button"
          onClick={() => setShowAbout(true)}
          className="text-[10px] text-amber-400/60 hover:text-amber-400 transition-colors font-display font-medium uppercase tracking-wider"
        >
          How it works
        </button>
      </div>

      <AboutModal open={showAbout} onClose={() => setShowAbout(false)} />

      {/* Quick routes */}
      <div>
        <p className="text-[10px] font-display font-medium text-white/25 uppercase tracking-wider mb-2">Quick routes</p>
        <div className="flex flex-wrap gap-1.5">
          {PRESETS.map(p => (
            <button
              key={p.label}
              type="button"
              onClick={() => applyPreset(p)}
              className="text-[10px] font-display font-medium bg-white/5 text-white/40 px-2.5 py-1 rounded-full hover:bg-amber-500/10 hover:text-amber-400 transition-all border border-white/5 hover:border-amber-500/20"
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        {/* Connected origin/destination inputs */}
        <div className="relative flex flex-col gap-3">
          {/* Connecting line between dots */}
          <div className="absolute left-[3px] top-[10px] bottom-[60px] w-px bg-gradient-to-b from-safe-400/40 via-white/10 to-danger-400/40" />

          <PlaceInput
            label="Origin"
            placeholder="Search city or place..."
            value={originText}
            onChange={(text) => {
              setOriginText(text)
              setOriginCoords(null)
            }}
            onSelect={(name, lat, lon) => {
              setOriginText(name.split(',')[0])
              setOriginCoords({ lat, lon })
            }}
            variant="origin"
          />

          <PlaceInput
            label="Destination"
            placeholder="Search city or place..."
            value={destText}
            onChange={(text) => {
              setDestText(text)
              setDestCoords(null)
            }}
            onSelect={(name, lat, lon) => {
              setDestText(name.split(',')[0])
              setDestCoords({ lat, lon })
            }}
            variant="destination"
          />
        </div>

        {/* Departure hour */}
        <div className="flex flex-col gap-1.5">
          <label className="text-[10px] font-display font-medium text-white/25 uppercase tracking-wider">
            Departure Hour (optional)
          </label>
          <input
            className="bg-white/5 border border-white/8 rounded-lg px-3 py-2 text-sm text-white placeholder-white/25 focus:outline-none focus:border-amber-500/50 transition-all font-body"
            type="number"
            min={0}
            max={23}
            placeholder="e.g. 18 for 6 PM"
            value={departureHour}
            onChange={e => setDepartureHour(e.target.value)}
          />
        </div>

        <button
          type="submit"
          disabled={!canSubmit}
          className={`relative rounded-xl py-3 font-display font-semibold text-sm transition-all overflow-hidden ${
            canSubmit
              ? 'bg-gradient-to-r from-amber-500 to-amber-600 text-navy-900 hover:from-amber-400 hover:to-amber-500 shadow-glow-amber active:scale-[0.98]'
              : 'bg-white/5 text-white/25 cursor-not-allowed'
          }`}
        >
          {loading ? 'Scoring routes...' : !originCoords || !destCoords ? 'Select origin & destination' : 'Find Safest Route'}
        </button>
      </form>
    </div>
  )
}
