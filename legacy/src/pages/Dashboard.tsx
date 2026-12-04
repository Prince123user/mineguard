import { Link } from 'react-router-dom'
import { alerts, sites } from '../data/mockData'
import { RiskBadge } from '../components/RiskBadge'

export function Dashboard() {
  const openAlerts = alerts.filter((a) => !a.resolved)
  const highRisk = sites.filter((s) => s.riskLevel === 'High').length
  const forecastExceedances = 5

  return (
    <div className="page">
      <div className="page-title-row">
        <div>
          <h1>Compliance Overview</h1>
          <p className="subtitle">Illustrative sample data · Updated today 09:12</p>
        </div>
        <div className="toolbar">
          <select className="select" defaultValue="period" aria-label="Period">
            <option value="period">Period</option>
            <option>Last 7 days</option>
            <option>Last 30 days</option>
          </select>
          <Link to="/upload" className="btn btn-primary">
            Upload data
          </Link>
        </div>
      </div>

      <div className="kpi-grid">
        <KpiCard label="Sites monitored" value="12" hint="Across all regions" />
        <KpiCard label="High-risk sites" value={String(highRisk)} hint="Need inspection" accent="warn" />
        <KpiCard label="Forecast exceedances" value={String(forecastExceedances)} hint="Next 7 days" />
        <KpiCard
          label="Open alerts"
          value={String(openAlerts.length)}
          hint={`${openAlerts.filter((a) => !a.acknowledged).length} unacknowledged`}
          accent="alert"
        />
      </div>

      <div className="two-col">
        <section className="card">
          <div className="card-header">
            <h2>Site risk ranking</h2>
            <div className="chip-row">
              {['All', 'High', 'Medium', 'Low'].map((f) => (
                <button key={f} type="button" className={`chip ${f === 'All' ? 'active' : ''}`}>
                  {f}
                </button>
              ))}
            </div>
          </div>
          <table className="data-table">
            <thead>
              <tr>
                <th>Site</th>
                <th>Risk score</th>
                <th>Top factor</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {sites.slice(0, 5).map((site) => (
                <tr key={site.id}>
                  <td>
                    <Link to={`/sites/${site.id}`}>{site.name}</Link>
                  </td>
                  <td>
                    <RiskBadge level={site.riskLevel} />
                    <span className="score-muted">{site.riskScore.toFixed(2)}</span>
                  </td>
                  <td>{site.topFactor}</td>
                  <td className="cell-action">
                    <Link to={`/sites/${site.id}`}>›</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className="card">
          <div className="card-header">
            <h2>Recent alerts</h2>
            <Link to="/alerts" className="link-muted">
              View all
            </Link>
          </div>
          <ul className="alert-list compact">
            {alerts.slice(0, 3).map((a) => (
              <li key={a.id}>
                <RiskBadge level={a.severity} />
                <div>
                  <strong>{a.siteName}</strong>
                  <span>{a.title}</span>
                </div>
                <time>{a.timestamp.replace('Today ', '')}</time>
              </li>
            ))}
          </ul>
          <div className="legend-box">
            <strong>Risk levels</strong>
            <p>High above 0.70 · Medium 0.40 to 0.70 · Low below 0.40</p>
          </div>
        </section>
      </div>
    </div>
  )
}

function KpiCard({
  label,
  value,
  hint,
  accent,
}: {
  label: string
  value: string
  hint: string
  accent?: 'warn' | 'alert'
}) {
  return (
    <div className={`kpi-card ${accent ?? ''}`}>
      <span className="kpi-label">{label}</span>
      <span className="kpi-value">{value}</span>
      <span className="kpi-hint">{hint}</span>
    </div>
  )
}
