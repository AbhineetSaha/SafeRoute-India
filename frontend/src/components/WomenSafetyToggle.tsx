type Props = {
  enabled: boolean
  onToggle: (value: boolean) => void
}

export default function WomenSafetyToggle({ enabled, onToggle }: Props) {
  return (
    <div
      className={`rounded-xl shadow px-4 py-3 flex items-center justify-between transition-colors ${
        enabled ? 'bg-purple-50 border border-purple-200' : 'bg-white'
      }`}
    >
      <div className="flex items-center gap-2">
        <span className="text-lg">🛡️</span>
        <div>
          <span className="text-sm font-semibold text-gray-800">Women's Safety Mode</span>
          {enabled && (
            <p className="text-xs text-purple-600 mt-0.5">
              Enhanced scoring · SOS active · Community reports visible
            </p>
          )}
        </div>
      </div>
      <button
        onClick={() => onToggle(!enabled)}
        className={`w-11 h-6 rounded-full transition-colors ${
          enabled ? 'bg-purple-600' : 'bg-gray-300'
        } relative`}
      >
        <span
          className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform ${
            enabled ? 'translate-x-5' : ''
          }`}
        />
      </button>
    </div>
  )
}
