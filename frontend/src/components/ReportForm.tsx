import { useState } from 'react'
import { submitReport } from '../services/api'

const REPORT_TYPES = [
  { value: 'harassment', label: 'Harassment / Eve Teasing' },
  { value: 'poor_lighting', label: 'Poor Lighting / Dark Area' },
  { value: 'unsafe_area', label: 'Unsafe / Deserted Area' },
  { value: 'stalking', label: 'Stalking' },
  { value: 'unsafe_transport', label: 'Unsafe Transport' },
  { value: 'positive_safe_area', label: '✓ Safe Area (Positive)' },
  { value: 'other', label: 'Other' },
]

function getReporterId(): string {
  const key = 'saferoute_reporter_id'
  let id = localStorage.getItem(key)
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem(key, id)
  }
  return id
}

type Props = {
  onClose: () => void
  mapCenter?: [number, number] | null
  onReportSubmitted?: () => void
}

export default function ReportForm({ onClose, mapCenter, onReportSubmitted }: Props) {
  const [reportType, setReportType] = useState('unsafe_area')
  const [severity, setSeverity] = useState(3)
  const [description, setDescription] = useState('')
  const [lat, setLat] = useState(mapCenter ? String(mapCenter[0]) : '')
  const [lon, setLon] = useState(mapCenter ? String(mapCenter[1]) : '')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  function useGPS() {
    if (!navigator.geolocation) return
    navigator.geolocation.getCurrentPosition(
      pos => {
        setLat(String(pos.coords.latitude.toFixed(6)))
        setLon(String(pos.coords.longitude.toFixed(6)))
      },
      () => setError('Could not access GPS.')
    )
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)

    const latNum = parseFloat(lat)
    const lonNum = parseFloat(lon)
    if (isNaN(latNum) || isNaN(lonNum)) {
      setError('Please enter valid coordinates.')
      return
    }
    if (latNum < 6.5 || latNum > 37.1 || lonNum < 68.0 || lonNum > 97.5) {
      setError('Coordinates must be within India.')
      return
    }

    setSubmitting(true)
    try {
      await submitReport({
        report_type: reportType,
        latitude: latNum,
        longitude: lonNum,
        severity,
        description: description.trim() || undefined,
      }, getReporterId())
      setSuccess(true)
      onReportSubmitted?.()
      setTimeout(() => onClose(), 1500)
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Failed to submit report.')
    } finally {
      setSubmitting(false)
    }
  }

  if (success) {
    return (
      <div className="bg-white rounded-2xl shadow-xl p-6 w-full max-w-sm text-center">
        <p className="text-3xl mb-2">✅</p>
        <p className="text-sm font-semibold text-green-700">Report submitted! Thank you.</p>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-2xl shadow-xl p-5 w-full max-w-sm flex flex-col gap-3 max-h-[85vh] overflow-y-auto">
      <div className="flex items-center justify-between">
        <h3 className="font-bold text-gray-800 text-base">Report Unsafe Area</h3>
        <button
          onClick={onClose}
          className="w-7 h-7 rounded-full bg-gray-100 flex items-center justify-center text-gray-500 hover:bg-gray-200 text-sm"
        >
          ✕
        </button>
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-3">
        {/* Report type */}
        <div className="flex flex-col gap-1">
          <label className="text-xs font-semibold text-gray-600 uppercase tracking-wide">
            Type
          </label>
          <select
            value={reportType}
            onChange={e => setReportType(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
          >
            {REPORT_TYPES.map(t => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </div>

        {/* Severity slider */}
        <div className="flex flex-col gap-1">
          <label className="text-xs font-semibold text-gray-600 uppercase tracking-wide">
            Severity: {severity}/5
          </label>
          <input
            type="range"
            min={1}
            max={5}
            value={severity}
            onChange={e => setSeverity(Number(e.target.value))}
            className="accent-purple-600"
          />
          <div className="flex justify-between text-xs text-gray-400">
            <span>Low</span>
            <span>High</span>
          </div>
        </div>

        {/* Location */}
        <div className="flex flex-col gap-1">
          <div className="flex items-center justify-between">
            <label className="text-xs font-semibold text-gray-600 uppercase tracking-wide">
              Location
            </label>
            <button
              type="button"
              onClick={useGPS}
              className="text-xs text-purple-600 hover:underline"
            >
              📍 Use my GPS
            </button>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input
              type="number"
              step="any"
              placeholder="Latitude"
              value={lat}
              onChange={e => setLat(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
              required
            />
            <input
              type="number"
              step="any"
              placeholder="Longitude"
              value={lon}
              onChange={e => setLon(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500"
              required
            />
          </div>
        </div>

        {/* Description */}
        <div className="flex flex-col gap-1">
          <label className="text-xs font-semibold text-gray-600 uppercase tracking-wide">
            Description (optional)
          </label>
          <textarea
            value={description}
            onChange={e => setDescription(e.target.value)}
            maxLength={500}
            rows={2}
            placeholder="What happened? Any details to help others..."
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-purple-500"
          />
          <span className="text-xs text-gray-400 text-right">{description.length}/500</span>
        </div>

        {error && (
          <p className="text-xs text-red-600 bg-red-50 rounded-lg p-2">{error}</p>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="bg-purple-600 text-white rounded-xl py-2.5 font-semibold text-sm hover:bg-purple-700 disabled:opacity-60 transition-colors"
        >
          {submitting ? 'Submitting…' : 'Submit Report'}
        </button>
      </form>

      <p className="text-xs text-gray-400 text-center">
        Reports are anonymous and expire after 6 months.
      </p>
    </div>
  )
}
