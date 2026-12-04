import { Link, useParams } from 'react-router-dom'
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { chartReadings, shapFactors, sites } from '../data/mockData'
import { RiskBadge } from '../components/RiskBadge'

export function SiteDetail() {
  const { siteId } = useParams()
  const site = sites.find((s) => s.id === siteId) ?? sites[0]

  const chartData = chartReadings.map((r) => ({
    ...r,
    actualLine: r.actual,
    forecastLine: r.forecast ?? (r.day === 'Today' ? r.actual : undefined),
  }))

  return (
    <div className="page">
      <div className="page-title-row">
        <div>
          <h1>{site.name}</h1>
          <p className="subtitle">Illustrative sample data</p>
        </div>
        <div className="toolbar">
          <button type="button" className="btn btn-secondary">
            Log corrective action
          </button>
          <Link to="/reports" className="btn btn-primary">
            Generate report
          </Link>
        </div>
      </div>

      <div className="tabs">
        <button type="button" className="tab active">
          Overview
        </button>
        <button type="button" className="tab">
          Parameters
        </button>
        <button type="button" className="tab">
          Inspections
        </button>
        <button type="button" className="tab">
          History
        </button>
      </div>

      <div className="callout">
        Recommended action: schedule an inspection and review sediment pond controls before forecast
        exceedance.
      </div>

      <div className="metric-row">
        <div className="metric-card highlight">
          <span>Final risk score</span>
          <strong>
            {site.riskScore.toFixed(2)} <RiskBadge level={site.riskLevel} />
          </strong>
        </div>
        <div className="metric-card">
          <span>Classifier (Random Forest)</span>
          <strong>0.79</strong>
        </div>
        <div className="metric-card">
          <span>LSTM exceedance probability</span>
          <strong>0.88</strong>
        </div>
      </div>

      <div className="two-col">
        <section className="card">
          <div className="card-header">
            <div>
              <h2>Total suspended solids</h2>
              <p className="subtitle">Regulatory limit · Forecast starts at today</p>
            </div>
          </div>
          <p className="chart-caption">Past readings · Next 7 days — Solid line: actual. Dotted line: LSTM forecast.</p>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={280}>
              <ComposedChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="day" tick={{ fontSize: 11 }} />
                <YAxis domain={[35, 70]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <ReferenceLine y={50} stroke="#dc2626" strokeDasharray="4 4" label="Limit" />
                <Line type="monotone" dataKey="actualLine" name="Actual" stroke="#0f766e" strokeWidth={2} dot={false} connectNulls={false} />
                <Line
                  type="monotone"
                  dataKey="forecastLine"
                  name="LSTM forecast"
                  stroke="#0f766e"
                  strokeWidth={2}
                  strokeDasharray="6 4"
                  dot={false}
                  connectNulls
                />
                <Area type="monotone" dataKey="limit" fill="transparent" stroke="transparent" />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="card">
          <h2>Why this score</h2>
          <p className="subtitle">Feature importance (SHAP-style values).</p>
          <ul className="shap-list">
            {shapFactors.map((f) => (
              <li key={f.name}>
                <span>{f.name}</span>
                <div className="bar-track">
                  <div className="bar-fill" style={{ width: `${f.value * 100}%` }} />
                </div>
                <span className="shap-val">{f.value.toFixed(2)}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  )
}
