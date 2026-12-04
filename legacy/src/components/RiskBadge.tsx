import type { RiskLevel } from '../data/mockData'

const styles: Record<RiskLevel, string> = {
  High: 'risk-badge risk-high',
  Medium: 'risk-badge risk-medium',
  Low: 'risk-badge risk-low',
}

export function RiskBadge({ level }: { level: RiskLevel }) {
  return <span className={styles[level]}>{level}</span>
}
