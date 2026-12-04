import { Link } from 'react-router-dom'
import { sites } from '../data/mockData'
import { RiskBadge } from '../components/RiskBadge'

const forecastRows = sites.map((s, i) => ({
  site: s,
  parameter: ['TSS', 'Tailings', 'Rainfall', 'PM10', 'TSS', 'Tailings'][i] ?? 'TSS',
  prob: [0.88, 0.72, 0.45, 0.51, 0.22, 0.68][i] ?? 0.5,
  day: ['Day 5', 'Day 3', '—', 'Day 7', '—', 'Day 2'][i] ?? 'Day 4',
}))

export function Forecasts() {
  return (
    <div className="page">
      <div className="page-title-row">
        <div>
          <h1>Forecasts</h1>
          <p className="subtitle">7-day LSTM exceedance outlook · Illustrative sample data</p>
        </div>
        <select className="select" defaultValue="7">
          <option value="7">Next 7 days</option>
          <option value="14">Next 14 days</option>
        </select>
      </div>

      <section className="card">
        <table className="data-table">
          <thead>
            <tr>
              <th>Site</th>
              <th>Parameter</th>
              <th>Exceedance probability</th>
              <th>Earliest exceedance</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {forecastRows.map(({ site, parameter, prob, day }) => (
              <tr key={site.id}>
                <td>
                  <Link to={`/sites/${site.id}`}>{site.name}</Link>
                </td>
                <td>{parameter}</td>
                <td>
                  <div className="prob-cell">
                    <div className="bar-track inline">
                      <div className="bar-fill" style={{ width: `${prob * 100}%` }} />
                    </div>
                    <span>{prob.toFixed(2)}</span>
                    {prob >= 0.7 && <RiskBadge level="High" />}
                  </div>
                </td>
                <td>{day}</td>
                <td className="cell-action">
                  <Link to={`/sites/${site.id}`}>View chart ›</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
