import type { RiskLevel } from '../types'

type Props = {
  score: number
  riskLevel: RiskLevel
  size?: 'sm' | 'lg'
}

const RISK_CONFIG: Record<RiskLevel, { glow: string; color: string; label: string; border: string }> = {
  low:       { glow: 'shadow-[0_0_12px_rgba(16,185,129,0.4)]', color: 'text-safe-400',   label: 'Low Risk',      border: 'border-safe-500/30' },
  moderate:  { glow: 'shadow-[0_0_12px_rgba(245,158,11,0.4)]', color: 'text-amber-400',   label: 'Moderate Risk', border: 'border-amber-500/30' },
  high:      { glow: 'shadow-[0_0_12px_rgba(249,115,22,0.4)]', color: 'text-orange-400',  label: 'High Risk',     border: 'border-orange-500/30' },
  very_high: { glow: 'shadow-[0_0_12px_rgba(239,68,68,0.4)]',  color: 'text-danger-400',  label: 'Very High',     border: 'border-danger-500/30' },
}

export function scoreColor(score: number): string {
  if (score >= 75) return '#10b981'
  if (score >= 50) return '#f59e0b'
  if (score >= 25) return '#f97316'
  return '#ef4444'
}

export default function SafetyScore({ score, riskLevel, size = 'sm' }: Props) {
  const cfg = RISK_CONFIG[riskLevel]
  const isLg = size === 'lg'
  const color = scoreColor(score)

  return (
    <div className="flex items-center gap-2.5">
      <div
        className={`${isLg ? 'w-14 h-14 text-xl' : 'w-10 h-10 text-base'}
          rounded-full border ${cfg.border} bg-white/5 flex items-center justify-center
          font-display font-bold ${cfg.color} shrink-0 ${cfg.glow} glow-badge`}
        style={{ textShadow: `0 0 8px ${color}60` }}
      >
        {score}
      </div>
      <div>
        <div className={`font-display font-semibold ${cfg.color} ${isLg ? 'text-sm' : 'text-xs'}`}>
          {cfg.label}
        </div>
        {isLg && (
          <div className="text-[10px] text-white/30 font-display">Safety score / 100</div>
        )}
      </div>
    </div>
  )
}
