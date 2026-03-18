import type { RiskProfile as RiskProfileType } from '../types'

type Props = {
  profile: RiskProfileType
}

const controllabilityColors = {
  high: { bg: 'bg-green-100', text: 'text-green-700', label: 'Mostly driver-controllable' },
  moderate: { bg: 'bg-yellow-100', text: 'text-yellow-700', label: 'Mixed risk factors' },
  low: { bg: 'bg-red-100', text: 'text-red-700', label: 'Mostly environmental' },
}

export default function RiskProfile({ profile }: Props) {
  const ctrl = controllabilityColors[profile.controllability_label] ?? controllabilityColors.moderate

  return (
    <div className="mt-2 bg-gray-50 rounded-lg p-2.5 flex flex-col gap-2">
      <p className="text-xs font-semibold text-gray-800">Risk Profile</p>

      {/* Top causes as horizontal stacked bar */}
      {profile.top_causes.length > 0 && (
        <div>
          <div className="flex rounded-full overflow-hidden h-3">
            {profile.top_causes.map((cause, i) => (
              <div
                key={cause.cause}
                className="h-full"
                style={{
                  width: `${cause.percentage}%`,
                  backgroundColor: cause.is_controllable
                    ? ['#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe', '#dbeafe'][i]
                    : ['#f97316', '#fb923c', '#fdba74', '#fed7aa', '#ffedd5'][i],
                  minWidth: cause.percentage > 0 ? '4px' : '0',
                }}
                title={`${cause.cause}: ${cause.percentage}%`}
              />
            ))}
          </div>
          <div className="flex flex-wrap gap-x-3 gap-y-0.5 mt-1.5">
            {profile.top_causes.map((cause, i) => (
              <div key={cause.cause} className="flex items-center gap-1 text-xs">
                <span
                  className="w-2 h-2 rounded-full shrink-0"
                  style={{
                    backgroundColor: cause.is_controllable
                      ? ['#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe', '#dbeafe'][i]
                      : ['#f97316', '#fb923c', '#fdba74', '#fed7aa', '#ffedd5'][i],
                  }}
                />
                <span className="text-gray-600">{cause.cause}</span>
                <span className="text-gray-400">{cause.percentage}%</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Controllability badge */}
      <div className={`flex items-center gap-1.5 text-xs ${ctrl.bg} rounded-full px-2 py-0.5 w-fit`}>
        <span className={`font-semibold ${ctrl.text}`}>{ctrl.label}</span>
        <span className="text-gray-400">({Math.round(profile.controllability * 100)}%)</span>
      </div>
    </div>
  )
}
