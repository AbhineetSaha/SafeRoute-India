import type { RiskLevel } from '../types'

type Props = {
  score: number
  riskLevel: RiskLevel
  size?: 'sm' | 'lg'
}

const RISK_CONFIG: Record<RiskLevel, { bg: string; text: string; label: string; ring: string }> = {
  low:       { bg: 'bg-green-100',  text: 'text-green-800',  label: 'Low Risk',      ring: 'ring-green-400' },
  moderate:  { bg: 'bg-yellow-100', text: 'text-yellow-800', label: 'Moderate Risk', ring: 'ring-yellow-400' },
  high:      { bg: 'bg-orange-100', text: 'text-orange-800', label: 'High Risk',      ring: 'ring-orange-400' },
  very_high: { bg: 'bg-red-100',    text: 'text-red-800',    label: 'Very High Risk', ring: 'ring-red-500' },
}

export function scoreColor(score: number): string {
  if (score >= 75) return '#057a55'
  if (score >= 50) return '#d97706'
  if (score >= 25) return '#ea580c'
  return '#dc2626'
}

export default function SafetyScore({ score, riskLevel, size = 'sm' }: Props) {
  const cfg = RISK_CONFIG[riskLevel]
  const isLg = size === 'lg'

  return (
    <div className="flex items-center gap-2">
      {/* Circular score badge */}
      <div
        className={`${isLg ? 'w-14 h-14 text-xl' : 'w-10 h-10 text-base'}
          rounded-full ring-2 ${cfg.ring} ${cfg.bg} flex items-center justify-center
          font-bold ${cfg.text} shrink-0`}
      >
        {score}
      </div>
      <div>
        <div className={`font-semibold ${cfg.text} ${isLg ? 'text-base' : 'text-sm'}`}>
          {cfg.label}
        </div>
        {isLg && (
          <div className="text-xs text-gray-500">Safety score out of 100</div>
        )}
      </div>
    </div>
  )
}
