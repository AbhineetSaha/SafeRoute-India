type Props = {
  open: boolean
  onClose: () => void
}

const DATA_SOURCES = [
  { name: 'MoRTH', desc: 'Ministry of Road Transport & Highways annual reports' },
  { name: 'NCRB', desc: 'National Crime Records Bureau state/city-wise data' },
  { name: 'data.gov.in', desc: 'Open Government Data Platform India (OGD API)' },
  { name: 'iRAD', desc: 'Integrated Road Accident Database (GPS-precise)' },
]

const SEVERITY_WEIGHTS = [
  { level: 'Fatal', weight: '10.0x', color: 'bg-red-100 text-red-700' },
  { level: 'Grievous', weight: '4.0x', color: 'bg-orange-100 text-orange-700' },
  { level: 'Minor', weight: '1.5x', color: 'bg-yellow-100 text-yellow-700' },
  { level: 'Damage Only', weight: '0.5x', color: 'bg-gray-100 text-gray-700' },
]

export default function AboutModal({ open, onClose }: Props) {
  if (!open) return null

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div
        className="bg-white rounded-2xl shadow-2xl max-w-lg w-full max-h-[85vh] overflow-y-auto p-6 flex flex-col gap-5"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-gray-900">How SafeRoute Works</h2>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center text-gray-500 hover:bg-gray-200"
          >
            x
          </button>
        </div>

        {/* Scoring Algorithm */}
        <section>
          <h3 className="text-sm font-bold text-gray-800 mb-2">Scoring Algorithm</h3>
          <div className="bg-blue-50 rounded-xl p-4 text-sm text-gray-700 space-y-2">
            <p>Each route is scored <strong>0-100</strong> (higher = safer) using:</p>
            <ol className="list-decimal list-inside space-y-1 text-xs">
              <li>Query all accidents within <strong>100m</strong> of the route polyline using PostGIS spatial indexing</li>
              <li>Weight each accident by <strong>severity</strong>, <strong>recency</strong> (3-year exponential decay), and <strong>time of day</strong></li>
              <li>Normalize total weighted score by route length (per km)</li>
              <li>Map density to score: <code className="bg-white px-1 rounded">score = 100 x e^(-density/3)</code></li>
            </ol>
          </div>
        </section>

        {/* Severity Weights */}
        <section>
          <h3 className="text-sm font-bold text-gray-800 mb-2">Severity Weights</h3>
          <div className="grid grid-cols-2 gap-2">
            {SEVERITY_WEIGHTS.map(s => (
              <div key={s.level} className={`${s.color} rounded-lg px-3 py-2 flex items-center justify-between`}>
                <span className="text-xs font-semibold">{s.level}</span>
                <span className="text-xs font-bold">{s.weight}</span>
              </div>
            ))}
          </div>
        </section>

        {/* Time-of-Day */}
        <section>
          <h3 className="text-sm font-bold text-gray-800 mb-2">Time-of-Day Weights</h3>
          <div className="flex gap-2 text-xs">
            <div className="flex-1 bg-orange-50 rounded-lg p-2 text-center">
              <p className="font-bold text-orange-700">1.4x</p>
              <p className="text-gray-500">Rush Hours</p>
              <p className="text-gray-400">7-9 AM, 6-9 PM</p>
            </div>
            <div className="flex-1 bg-red-50 rounded-lg p-2 text-center">
              <p className="font-bold text-red-700">1.6x</p>
              <p className="text-gray-500">Late Night</p>
              <p className="text-gray-400">10 PM - 4 AM</p>
            </div>
            <div className="flex-1 bg-green-50 rounded-lg p-2 text-center">
              <p className="font-bold text-green-700">1.0x</p>
              <p className="text-gray-500">Off-Peak</p>
              <p className="text-gray-400">Other hours</p>
            </div>
          </div>
        </section>

        {/* Risk Levels */}
        <section>
          <h3 className="text-sm font-bold text-gray-800 mb-2">Risk Classification</h3>
          <div className="flex gap-1.5 text-xs">
            {[
              { range: '75-100', label: 'Low', color: 'bg-green-500' },
              { range: '50-74', label: 'Moderate', color: 'bg-yellow-500' },
              { range: '25-49', label: 'High', color: 'bg-orange-500' },
              { range: '0-24', label: 'Very High', color: 'bg-red-500' },
            ].map(r => (
              <div key={r.label} className="flex-1 flex items-center gap-1.5 bg-gray-50 rounded-lg px-2 py-1.5">
                <div className={`w-2.5 h-2.5 rounded-full ${r.color}`} />
                <div>
                  <p className="font-semibold">{r.label}</p>
                  <p className="text-gray-400">{r.range}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Data Sources */}
        <section>
          <h3 className="text-sm font-bold text-gray-800 mb-2">Data Sources</h3>
          <div className="space-y-1.5">
            {DATA_SOURCES.map(d => (
              <div key={d.name} className="flex gap-2 text-xs bg-gray-50 rounded-lg px-3 py-2">
                <span className="font-bold text-gray-700 shrink-0 w-20">{d.name}</span>
                <span className="text-gray-500">{d.desc}</span>
              </div>
            ))}
          </div>
        </section>

        {/* Tech Stack */}
        <section>
          <h3 className="text-sm font-bold text-gray-800 mb-2">Tech Stack</h3>
          <div className="flex flex-wrap gap-1.5 text-xs">
            {['FastAPI', 'PostGIS', 'OSRM', 'React', 'Leaflet', 'Redis', 'Docker', 'SQLAlchemy'].map(t => (
              <span key={t} className="bg-gray-100 text-gray-600 px-2.5 py-1 rounded-full">{t}</span>
            ))}
          </div>
        </section>
      </div>
    </div>
  )
}
