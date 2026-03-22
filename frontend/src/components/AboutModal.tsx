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
  { level: 'Fatal', weight: '10.0x', color: 'bg-danger-500/15 text-danger-400 border-danger-500/15' },
  { level: 'Grievous', weight: '4.0x', color: 'bg-orange-500/15 text-orange-400 border-orange-500/15' },
  { level: 'Minor', weight: '1.5x', color: 'bg-amber-500/15 text-amber-400 border-amber-500/15' },
  { level: 'Damage Only', weight: '0.5x', color: 'bg-white/5 text-white/40 border-white/8' },
]

export default function AboutModal({ open, onClose }: Props) {
  if (!open) return null

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div
        className="glass-panel rounded-2xl shadow-panel max-w-lg w-full max-h-[85vh] overflow-y-auto p-6 flex flex-col gap-5 animate-fade-in"
        onClick={e => e.stopPropagation()}
      >
        <div className="flex items-center justify-between">
          <h2 className="text-base font-display font-bold text-white/80">How SafeRoute Works</h2>
          <button
            onClick={onClose}
            className="w-7 h-7 rounded-full bg-white/5 flex items-center justify-center text-white/40 hover:text-white/70 hover:bg-white/10 transition-all"
          >
            &times;
          </button>
        </div>

        {/* Scoring Algorithm */}
        <section>
          <h3 className="text-[10px] font-display font-bold text-amber-400 mb-2 uppercase tracking-wider">Scoring Algorithm</h3>
          <div className="bg-amber-500/5 border border-amber-500/10 rounded-xl p-4 text-[11px] text-white/50 space-y-2">
            <p>Each route is scored <strong className="text-white/70">0-100</strong> (higher = safer):</p>
            <ol className="list-decimal list-inside space-y-1 text-[11px]">
              <li>Query accidents within <strong className="text-white/70">100m</strong> of the route using PostGIS</li>
              <li>Weight by <strong className="text-white/70">severity</strong>, <strong className="text-white/70">recency</strong> (3-year decay), and <strong className="text-white/70">time of day</strong></li>
              <li>Normalize weighted score by route length (per km)</li>
              <li>Map density to score: <code className="bg-white/5 px-1.5 py-0.5 rounded text-amber-300/80">score = 100 &times; e^(-density/3)</code></li>
            </ol>
          </div>
        </section>

        {/* Severity Weights */}
        <section>
          <h3 className="text-[10px] font-display font-bold text-amber-400 mb-2 uppercase tracking-wider">Severity Weights</h3>
          <div className="grid grid-cols-2 gap-2">
            {SEVERITY_WEIGHTS.map(s => (
              <div key={s.level} className={`${s.color} border rounded-lg px-3 py-2 flex items-center justify-between`}>
                <span className="text-[11px] font-display font-semibold">{s.level}</span>
                <span className="text-[11px] font-display font-bold">{s.weight}</span>
              </div>
            ))}
          </div>
        </section>

        {/* Time-of-Day */}
        <section>
          <h3 className="text-[10px] font-display font-bold text-amber-400 mb-2 uppercase tracking-wider">Time-of-Day Weights</h3>
          <div className="flex gap-2 text-[11px]">
            <div className="flex-1 bg-orange-500/10 border border-orange-500/10 rounded-lg p-2.5 text-center">
              <p className="font-display font-bold text-orange-400">1.4x</p>
              <p className="text-white/40 font-display">Rush Hours</p>
              <p className="text-white/20 text-[10px]">7-9 AM, 6-9 PM</p>
            </div>
            <div className="flex-1 bg-danger-500/10 border border-danger-500/10 rounded-lg p-2.5 text-center">
              <p className="font-display font-bold text-danger-400">1.6x</p>
              <p className="text-white/40 font-display">Late Night</p>
              <p className="text-white/20 text-[10px]">10 PM - 4 AM</p>
            </div>
            <div className="flex-1 bg-safe-500/10 border border-safe-500/10 rounded-lg p-2.5 text-center">
              <p className="font-display font-bold text-safe-400">1.0x</p>
              <p className="text-white/40 font-display">Off-Peak</p>
              <p className="text-white/20 text-[10px]">Other hours</p>
            </div>
          </div>
        </section>

        {/* Risk Levels */}
        <section>
          <h3 className="text-[10px] font-display font-bold text-amber-400 mb-2 uppercase tracking-wider">Risk Classification</h3>
          <div className="flex gap-1.5 text-[11px]">
            {[
              { range: '75-100', label: 'Low', color: '#10b981' },
              { range: '50-74', label: 'Moderate', color: '#f59e0b' },
              { range: '25-49', label: 'High', color: '#f97316' },
              { range: '0-24', label: 'Very High', color: '#ef4444' },
            ].map(r => (
              <div key={r.label} className="flex-1 flex items-center gap-1.5 bg-white/[0.03] rounded-lg px-2 py-2 border border-white/5">
                <div className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: r.color, boxShadow: `0 0 6px ${r.color}40` }} />
                <div>
                  <p className="font-display font-semibold text-white/50">{r.label}</p>
                  <p className="text-white/20 text-[10px]">{r.range}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Data Sources */}
        <section>
          <h3 className="text-[10px] font-display font-bold text-amber-400 mb-2 uppercase tracking-wider">Data Sources</h3>
          <div className="space-y-1.5">
            {DATA_SOURCES.map(d => (
              <div key={d.name} className="flex gap-2 text-[11px] bg-white/[0.03] rounded-lg px-3 py-2 border border-white/5">
                <span className="font-display font-bold text-amber-400/60 shrink-0 w-20">{d.name}</span>
                <span className="text-white/35">{d.desc}</span>
              </div>
            ))}
          </div>
        </section>

        {/* Tech Stack */}
        <section>
          <h3 className="text-[10px] font-display font-bold text-amber-400 mb-2 uppercase tracking-wider">Tech Stack</h3>
          <div className="flex flex-wrap gap-1.5 text-[10px]">
            {['FastAPI', 'PostGIS', 'OSRM', 'React', 'Leaflet', 'Redis', 'Docker', 'SQLAlchemy'].map(t => (
              <span key={t} className="bg-white/5 text-white/30 px-2.5 py-1 rounded-full border border-white/5 font-display">{t}</span>
            ))}
          </div>
        </section>
      </div>
    </div>
  )
}
