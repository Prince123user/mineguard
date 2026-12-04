export type RiskLevel = 'High' | 'Medium' | 'Low'

export interface Site {
  id: string
  name: string
  region: string
  riskScore: number
  riskLevel: RiskLevel
  topFactor: string
}

export interface Alert {
  id: string
  siteId: string
  siteName: string
  severity: RiskLevel
  title: string
  detail: string
  timestamp: string
  acknowledged: boolean
  resolved: boolean
  riskScore?: number
  recommendedActions?: string[]
}

export interface UserRecord {
  id: string
  name: string
  role: string
  assignedSites: string
  status: 'Active' | 'Invited'
}

export const sites: Site[] = [
  { id: '01', name: 'Mine Site 01', region: 'North', riskScore: 0.82, riskLevel: 'High', topFactor: 'Total suspended solids' },
  { id: '02', name: 'Mine Site 02', region: 'East', riskScore: 0.76, riskLevel: 'High', topFactor: 'Tailings level' },
  { id: '03', name: 'Mine Site 03', region: 'South', riskScore: 0.55, riskLevel: 'Medium', topFactor: 'Rainfall' },
  { id: '04', name: 'Mine Site 04', region: 'West', riskScore: 0.48, riskLevel: 'Medium', topFactor: 'PM10' },
  { id: '05', name: 'Mine Site 05', region: 'Central', riskScore: 0.32, riskLevel: 'Low', topFactor: 'Past violations' },
  { id: '06', name: 'Mine Site 06', region: 'North', riskScore: 0.71, riskLevel: 'High', topFactor: 'Tailings level' },
]

export const alerts: Alert[] = [
  {
    id: 'a1',
    siteId: '01',
    siteName: 'Mine Site 01',
    severity: 'High',
    title: 'TSS forecast to exceed limit within 7 days',
    detail: 'LSTM model predicts total suspended solids above regulatory limit by day 5.',
    timestamp: 'Today 09:12',
    acknowledged: false,
    resolved: false,
    riskScore: 0.82,
    recommendedActions: [
      'Schedule an on-site inspection.',
      'Review sediment pond controls.',
      'Increase water sampling frequency.',
    ],
  },
  {
    id: 'a2',
    siteId: '02',
    siteName: 'Mine Site 02',
    severity: 'High',
    title: 'Risk class raised to High',
    detail: 'Random Forest classifier updated risk from Medium to High.',
    timestamp: 'Today 08:40',
    acknowledged: false,
    resolved: false,
    riskScore: 0.76,
    recommendedActions: ['Review tailings dam instrumentation.', 'Notify site manager.'],
  },
  {
    id: 'a3',
    siteId: '06',
    siteName: 'Mine Site 06',
    severity: 'High',
    title: 'Tailings level above warning mark',
    detail: 'Storage level exceeded internal warning threshold.',
    timestamp: 'Yesterday',
    acknowledged: true,
    resolved: false,
  },
  {
    id: 'a4',
    siteId: '03',
    siteName: 'Mine Site 03',
    severity: 'Medium',
    title: 'Heavy rainfall flagged',
    detail: '24h rainfall above seasonal norm; runoff risk elevated.',
    timestamp: 'Yesterday',
    acknowledged: true,
    resolved: false,
  },
  {
    id: 'a5',
    siteId: '04',
    siteName: 'Mine Site 04',
    severity: 'Medium',
    title: 'PM10 trending upward',
    detail: 'Particulate readings increasing over 72 hours.',
    timestamp: '2 days ago',
    acknowledged: true,
    resolved: false,
  },
  {
    id: 'a6',
    siteId: '05',
    siteName: 'Mine Site 05',
    severity: 'Low',
    title: 'Routine check completed',
    detail: 'All parameters within limits.',
    timestamp: '3 days ago',
    acknowledged: true,
    resolved: true,
  },
  {
    id: 'a7',
    siteId: '01',
    siteName: 'Mine Site 01',
    severity: 'Medium',
    title: 'Sampling gap detected',
    detail: 'No upload for 48 hours; using last known values.',
    timestamp: '4 days ago',
    acknowledged: true,
    resolved: true,
  },
]

export const shapFactors = [
  { name: 'TSS trend', value: 0.31 },
  { name: 'Rainfall', value: 0.22 },
  { name: 'Tailings level', value: 0.17 },
  { name: 'Past violations', value: 0.12 },
  { name: 'PM10', value: 0.06 },
]

export const chartReadings = [
  { day: 'D-6', actual: 42, forecast: null as number | null, limit: 50 },
  { day: 'D-5', actual: 44, forecast: null, limit: 50 },
  { day: 'D-4', actual: 46, forecast: null, limit: 50 },
  { day: 'D-3', actual: 48, forecast: null, limit: 50 },
  { day: 'D-2', actual: 47, forecast: null, limit: 50 },
  { day: 'D-1', actual: 49, forecast: null, limit: 50 },
  { day: 'Today', actual: 51, forecast: 51, limit: 50 },
  { day: '+1', actual: null, forecast: 54, limit: 50 },
  { day: '+2', actual: null, forecast: 56, limit: 50 },
  { day: '+3', actual: null, forecast: 58, limit: 50 },
  { day: '+4', actual: null, forecast: 59, limit: 50 },
  { day: '+5', actual: null, forecast: 61, limit: 50 },
  { day: '+6', actual: null, forecast: 62, limit: 50 },
  { day: '+7', actual: null, forecast: 63, limit: 50 },
]

export const classificationModels = [
  { name: 'Random Forest', tag: 'Main classifier', best: true, accuracy: 0.9, precision: 0.89, recall: 0.91, f1: 0.9, rocAuc: 0.95 },
  { name: 'Decision Tree', tag: 'Rule-based', best: false, accuracy: 0.82, precision: 0.81, recall: 0.83, f1: 0.82, rocAuc: 0.86 },
  { name: 'Logistic Regression', tag: 'Baseline', best: false, accuracy: 0.78, precision: 0.77, recall: 0.76, f1: 0.76, rocAuc: 0.84 },
]

export const users: UserRecord[] = [
  { id: 'u1', name: 'User 01', role: 'Administrator', assignedSites: 'All sites', status: 'Active' },
  { id: 'u2', name: 'User 02', role: 'Compliance Officer', assignedSites: 'Sites 01 to 04', status: 'Active' },
  { id: 'u3', name: 'User 03', role: 'Regulator / Inspector', assignedSites: 'All sites', status: 'Active' },
  { id: 'u4', name: 'User 04', role: 'Management', assignedSites: 'All sites', status: 'Invited' },
]

export const rolePermissions = [
  { fn: 'Manage users and thresholds', admin: true, officer: false, inspector: false, mgmt: false },
  { fn: 'Encode and upload data', admin: true, officer: true, inspector: false, mgmt: false },
  { fn: 'View risk and alerts', admin: true, officer: true, inspector: true, mgmt: true },
  { fn: 'Generate reports', admin: true, officer: true, inspector: true, mgmt: true },
]

export const recentReports = [
  { id: 'r1', title: 'Mine Site 01: September', generated: 'Generated today', format: 'PDF' },
  { id: 'r2', title: 'Mine Site 02: September', generated: 'Generated yesterday', format: 'PDF' },
  { id: 'r3', title: 'All sites: Q3 summary', generated: 'Generated last week', format: 'Excel' },
  { id: 'r4', title: 'Mine Site 03: August', generated: 'Generated last month', format: 'PDF' },
]

export function riskLevelFromScore(score: number): RiskLevel {
  if (score > 0.7) return 'High'
  if (score >= 0.4) return 'Medium'
  return 'Low'
}
