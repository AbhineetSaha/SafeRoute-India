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
  color: 'green' | 'red'
}

function PlaceInput({ label, placeholder, value, onChange, onSelect, color }: PlaceInputProps) {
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

  const bgColor = color === 'green' ? 'bg-green-50' : 'bg-red-50'
  const textColor = color === 'green' ? 'text-green-800' : 'text-red-800'
  const dotColor = color === 'green' ? 'bg-green-500' : 'bg-red-500'

  return (
    <div ref={containerRef} className={`${bgColor} rounded-xl p-3 relative`}>
      <div className="flex items-center gap-2 mb-2">
        <div className={`w-2.5 h-2.5 rounded-full ${dotColor}`} />
        <p className={`text-xs font-bold ${textColor}`}>{label}</p>
      </div>
      <input
        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent bg-white"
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
        <div className="absolute right-5 top-[2.6rem]">
          <div className="w-4 h-4 border-2 border-gray-300 border-t-primary rounded-full animate-spin" />
        </div>
      )}
      {showDropdown && suggestions.length > 0 && (
        <ul className="absolute left-3 right-3 top-full mt-1 bg-white border border-gray-200 rounded-lg shadow-lg z-50 max-h-48 overflow-y-auto">
          {suggestions.map((s, i) => (
            <li
              key={`${s.lat}-${s.lon}-${i}`}
              className="px-3 py-2 text-sm text-gray-700 hover:bg-blue-50 cursor-pointer border-b border-gray-50 last:border-0"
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
    <div className="bg-white rounded-2xl shadow-lg p-5 flex flex-col gap-4">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">SafeRoute India</h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Find the safest route using real accident data
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowAbout(true)}
          className="text-xs text-primary hover:underline shrink-0 mt-1"
        >
          How it works
        </button>
      </div>

      <AboutModal open={showAbout} onClose={() => setShowAbout(false)} />

      {/* Presets */}
      <div>
        <p className="text-xs font-semibold text-gray-500 mb-2">Quick routes</p>
        <div className="flex flex-wrap gap-1.5">
          {PRESETS.map(p => (
            <button
              key={p.label}
              type="button"
              onClick={() => applyPreset(p)}
              className="text-xs bg-blue-50 text-blue-700 px-2.5 py-1 rounded-full hover:bg-blue-100 transition-colors"
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-3">
        <PlaceInput
          label="Origin"
          placeholder="Search place, e.g. Connaught Place"
          value={originText}
          onChange={(text) => {
            setOriginText(text)
            setOriginCoords(null)
          }}
          onSelect={(name, lat, lon) => {
            setOriginText(name.split(',')[0])
            setOriginCoords({ lat, lon })
          }}
          color="green"
        />

        <PlaceInput
          label="Destination"
          placeholder="Search place, e.g. Gurgaon"
          value={destText}
          onChange={(text) => {
            setDestText(text)
            setDestCoords(null)
          }}
          onSelect={(name, lat, lon) => {
            setDestText(name.split(',')[0])
            setDestCoords({ lat, lon })
          }}
          color="red"
        />

        <div className="flex flex-col gap-1">
          <label className="text-xs font-semibold text-gray-600 uppercase tracking-wide">
            Departure Hour (optional, 0-23)
          </label>
          <input
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary"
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
          className="bg-primary text-white rounded-xl py-2.5 font-semibold text-sm hover:bg-blue-700 disabled:opacity-60 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? 'Scoring routes\u2026' : !originCoords || !destCoords ? 'Select origin & destination' : 'Find Safest Route'}
        </button>
      </form>
    </div>
  )
}
