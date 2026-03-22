import type { RiskProfile as RiskProfileType } from '../types'

type Props = {
  profile: RiskProfileType
}

const controllabilityColors = {
  high: { bg: 'bg-safe-500/10', text: 'text-safe-400', label: 'Mostly driver-controllable' },
  moderate: { bg: 'bg-amber-500/10', text: 'text-amber-400', label: 'Mixed risk factors' },
  low: { bg: 'bg-danger-500/10', text: 'text-danger-400', label: 'Mostly environmental' },
}

export default function RiskProfile({ profile }: Props) {
  const ctrl = controllabilityColors[profile.controllability_label] ?? controllabilityColors.moderate

  return (
    <div className="mt-2 bg-white/[0.03] border border-white/5 rounded-lg p-2.5 flex flex-col gap-2">
      <p className="text-[10px] font-display font-semibold text-white/50 uppercase tracking-wider">Risk Profile</p>

      {profile.top_causes.length > 0 && (
        <div>
          <div className="flex rounded-full overflow-hidden h-2.5 bg-white/5">
            {profile.top_causes.map((cause, i) => (
              <div
                key={cause.cause}
                className="h-full transition-all"
                style={{
                  width: `${cause.percentage}%`,
                  backgroundColor: cause.is_controllable
                    ? ['#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe', '#dbeafe'][i]
                    : ['#f97316', '#fb923c', '#fdba74', '#fed7aa', '#ffedd5'][i],
                  minWidth: cause.percentage > 0 ? '4px' : '0',
                  opacity: 0.8,
                }}
                title={`${cause.cause}: ${cause.percentage}%`}
              />
            ))}
          </div>
          <div className="flex flex-wrap gap-x-3 gap-y-0.5 mt-1.5">
            {profile.top_causes.map((cause, i) => (
              <div key={cause.cause} className="flex items-center gap-1 text-[10px]">
                <span
                  className="w-1.5 h-1.5 rounded-full shrink-0"
                  style={{
                    backgroundColor: cause.is_controllable
                      ? ['#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe', '#dbeafe'][i]
                      : ['#f97316', '#fb923c', '#fdba74', '#fed7aa', '#ffedd5'][i],
                  }}
                />
                <span className="text-white/35">{cause.cause}</span>
                <span className="text-white/20">{cause.percentage}%</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className={`flex items-center gap-1.5 text-[10px] ${ctrl.bg} rounded-full px-2.5 py-1 w-fit border border-white/5`}>
        <span className={`font-display font-semibold ${ctrl.text}`}>{ctrl.label}</span>
        <span className="text-white/20">({Math.round(profile.controllability * 100)}%)</span>
      </div>
    </div>
  )
}
