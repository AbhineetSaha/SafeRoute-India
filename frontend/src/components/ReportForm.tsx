import { useState } from 'react'
import { submitReport } from '../services/api'

const REPORT_TYPES = [
  { value: 'harassment', label: 'Harassment / Eve Teasing' },
  { value: 'poor_lighting', label: 'Poor Lighting / Dark Area' },
  { value: 'unsafe_area', label: 'Unsafe / Deserted Area' },
  { value: 'stalking', label: 'Stalking' },
  { value: 'unsafe_transport', label: 'Unsafe Transport' },
  { value: 'positive_safe_area', label: 'Safe Area (Positive)' },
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
      <div className="glass-panel rounded-2xl shadow-panel p-6 w-full max-w-sm text-center animate-fade-in">
        <div className="w-12 h-12 rounded-full bg-safe-500/20 flex items-center justify-center mx-auto mb-3">
          <svg className="w-6 h-6 text-safe-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        </div>
        <p className="text-sm font-display font-semibold text-safe-400">Report submitted! Thank you.</p>
      </div>
    )
  }

  const inputClass = "w-full bg-white/5 border border-white/8 rounded-lg px-3 py-2.5 text-sm text-white placeholder-white/25 focus:outline-none focus:border-purple-500/50 transition-all font-body"

  return (
    <div className="glass-panel rounded-2xl shadow-panel p-5 w-full max-w-sm flex flex-col gap-3 max-h-[85vh] overflow-y-auto animate-slide-up">
      <div className="flex items-center justify-between">
        <h3 className="font-display font-bold text-white/80 text-sm">Report Unsafe Area</h3>
        <button
          onClick={onClose}
          className="w-7 h-7 rounded-full bg-white/5 flex items-center justify-center text-white/40 hover:text-white/70 hover:bg-white/10 text-xs transition-all"
        >
          &times;
        </button>
      </div>

      <form onSubmit={handleSubmit} className="flex flex-col gap-3">
        <div className="flex flex-col gap-1.5">
          <label className="text-[10px] font-display font-medium text-white/25 uppercase tracking-wider">Type</label>
          <select value={reportType} onChange={e => setReportType(e.target.value)} className={inputClass}>
            {REPORT_TYPES.map(t => (
              <option key={t.value} value={t.value} className="bg-navy-800 text-white">{t.label}</option>
            ))}
          </select>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-[10px] font-display font-medium text-white/25 uppercase tracking-wider">
            Severity: {severity}/5
          </label>
          <input
            type="range"
            min={1}
            max={5}
            value={severity}
            onChange={e => setSeverity(Number(e.target.value))}
            className="accent-purple-500 w-full"
          />
          <div className="flex justify-between text-[10px] text-white/15 font-display">
            <span>Low</span>
            <span>High</span>
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <div className="flex items-center justify-between">
            <label className="text-[10px] font-display font-medium text-white/25 uppercase tracking-wider">Location</label>
            <button type="button" onClick={useGPS} className="text-[10px] text-purple-400/70 hover:text-purple-400 font-display transition-colors">
              Use my GPS
            </button>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input type="number" step="any" placeholder="Latitude" value={lat} onChange={e => setLat(e.target.value)} className={inputClass} required />
            <input type="number" step="any" placeholder="Longitude" value={lon} onChange={e => setLon(e.target.value)} className={inputClass} required />
          </div>
        </div>

        <div className="flex flex-col gap-1.5">
          <label className="text-[10px] font-display font-medium text-white/25 uppercase tracking-wider">Description (optional)</label>
          <textarea
            value={description}
            onChange={e => setDescription(e.target.value)}
            maxLength={500}
            rows={2}
            placeholder="What happened? Any details to help others..."
            className={`${inputClass} resize-none`}
          />
          <span className="text-[10px] text-white/15 text-right">{description.length}/500</span>
        </div>

        {error && (
          <p className="text-[11px] text-danger-400 bg-danger-500/10 rounded-lg p-2 border border-danger-500/15">{error}</p>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="bg-purple-600 text-white rounded-xl py-2.5 font-display font-semibold text-sm hover:bg-purple-500 disabled:opacity-50 transition-all"
        >
          {submitting ? 'Submitting...' : 'Submit Report'}
        </button>
      </form>

      <p className="text-[10px] text-white/15 text-center">
        Reports are anonymous and expire after 6 months.
      </p>
    </div>
  )
}
