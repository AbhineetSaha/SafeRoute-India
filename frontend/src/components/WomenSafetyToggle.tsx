type Props = {
  enabled: boolean
  onToggle: (value: boolean) => void
}

export default function WomenSafetyToggle({ enabled, onToggle }: Props) {
  return (
    <div
      className={`rounded-xl px-4 py-3 flex items-center justify-between transition-all duration-300 ${
        enabled
          ? 'bg-purple-500/10 border border-purple-500/25'
          : 'glass-panel-lighter'
      }`}
    >
      <div className="flex items-center gap-2.5">
        <div className={`w-7 h-7 rounded-lg flex items-center justify-center transition-all ${
          enabled ? 'bg-purple-500/20' : 'bg-white/5'
        }`}>
          <svg className={`w-4 h-4 transition-colors ${enabled ? 'text-purple-400' : 'text-white/30'}`} fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M2.166 4.999A11.954 11.954 0 0010 1.944 11.954 11.954 0 0017.834 5C17.944 5.328 18 5.662 18 6c0 5.225-3.34 9.67-8 11.317C5.34 15.67 2 11.225 2 6c0-.338.056-.672.166-1.001z" clipRule="evenodd" />
          </svg>
        </div>
        <div>
          <span className={`text-xs font-display font-semibold transition-colors ${enabled ? 'text-purple-300' : 'text-white/50'}`}>
            Women's Safety Mode
          </span>
          {enabled && (
            <p className="text-[10px] text-purple-400/50 font-body mt-0.5">
              Enhanced scoring &middot; SOS active &middot; Community reports
            </p>
          )}
        </div>
      </div>
      <button
        onClick={() => onToggle(!enabled)}
        className={`w-10 h-5 rounded-full transition-all duration-300 ${
          enabled ? 'bg-purple-500' : 'bg-white/10'
        } relative`}
      >
        <span
          className={`absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform duration-300 ${
            enabled ? 'translate-x-5' : ''
          }`}
        />
      </button>
    </div>
  )
}
