import { Link } from 'react-router-dom'
import { sites } from '../data/mockData'
import { RiskBadge } from '../components/RiskBadge'

export function MiningSites() {
  return (
    <div className="page">
      <div className="page-title-row">
        <div>
          <h1>Mining Sites</h1>
          <p className="subtitle">Illustrative sample data</p>
        </div>
      </div>
      <section className="card">
        <table className="data-table">
          <thead>
            <tr>
              <th>Site</th>
              <th>Region</th>
              <th>Risk score</th>
              <th>Top factor</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {sites.map((site) => (
              <tr key={site.id}>
                <td>
                  <Link to={`/sites/${site.id}`}>{site.name}</Link>
                </td>
                <td>{site.region}</td>
                <td>
                  <RiskBadge level={site.riskLevel} />
                  <span className="score-muted">{site.riskScore.toFixed(2)}</span>
                </td>
                <td>{site.topFactor}</td>
                <td className="cell-action">
                  <Link to={`/sites/${site.id}`}>Open ›</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}
