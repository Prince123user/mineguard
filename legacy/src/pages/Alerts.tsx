import { useState } from 'react'
import { Link } from 'react-router-dom'
import { alerts, type Alert } from '../data/mockData'
import { RiskBadge } from '../components/RiskBadge'

type Filter = 'All' | 'High' | 'Medium' | 'Resolved'

export function AlertsPage() {
  const [filter, setFilter] = useState<Filter>('All')
  const [selectedId, setSelectedId] = useState(alerts[0]?.id ?? '')
  const [items, setItems] = useState(alerts)

  const filtered = items.filter((a) => {
    if (filter === 'Resolved') return a.resolved
    if (filter === 'All') return !a.resolved
    return !a.resolved && a.severity === filter
  })

  const selected = items.find((a) => a.id === selectedId) ?? items[0]

  const counts = {
    All: items.filter((a) => !a.resolved).length,
    High: items.filter((a) => !a.resolved && a.severity === 'High').length,
    Medium: items.filter((a) => !a.resolved && a.severity === 'Medium').length,
    Resolved: items.filter((a) => a.resolved).length,
  }

  function acknowledge(id: string) {
    setItems((prev) => prev.map((a) => (a.id === id ? { ...a, acknowledged: true } : a)))
  }

  function markAllRead() {
    setItems((prev) => prev.map((a) => ({ ...a, acknowledged: true })))
  }

  return (
    <div className="page">
      <div className="page-title-row">
        <div>
          <h1>Alerts</h1>
          <p className="subtitle">Illustrative sample data</p>
        </div>
        <button type="button" className="btn btn-secondary" onClick={markAllRead}>
          Mark all as read
        </button>
      </div>

      <div className="filter-tabs">
        {(['All', 'High', 'Medium', 'Resolved'] as Filter[]).map((f) => (
          <button
            key={f}
            type="button"
            className={filter === f ? 'active' : ''}
            onClick={() => setFilter(f)}
          >
            {f} ({counts[f]})
          </button>
        ))}
      </div>

      <div className="alerts-split">
        <ul className="alert-feed">
          {filtered.map((a) => (
            <li key={a.id}>
              <button
                type="button"
                className={`alert-row ${selected?.id === a.id ? 'selected' : ''} ${!a.acknowledged ? 'unread' : ''}`}
                onClick={() => setSelectedId(a.id)}
              >
                <RiskBadge level={a.severity} />
                <div>
                  <strong>{a.siteName}</strong>
                  <span>{a.title}</span>
                </div>
                <time>{a.timestamp}</time>
              </button>
            </li>
          ))}
        </ul>
        {selected && <AlertDetail alert={selected} onAcknowledge={() => acknowledge(selected.id)} />}
      </div>
    </div>
  )
}

function AlertDetail({ alert, onAcknowledge }: { alert: Alert; onAcknowledge: () => void }) {
  return (
    <aside className="card alert-detail">
      <RiskBadge level={alert.severity} />
      <h2>
        {alert.siteName}: {alert.title.split(' within')[0]}
      </h2>
      <p className="subtitle">
        {alert.timestamp}
        {alert.riskScore != null && <> · Risk score {alert.riskScore.toFixed(2)}</>}
      </p>
      <p>{alert.detail}</p>
      {alert.recommendedActions && (
        <>
          <h3>Recommended actions</h3>
          <ul className="bullet-list">
            {alert.recommendedActions.map((action) => (
              <li key={action}>{action}</li>
            ))}
          </ul>
        </>
      )}
      <div className="toolbar">
        <button type="button" className="btn btn-primary" onClick={onAcknowledge} disabled={alert.acknowledged}>
          {alert.acknowledged ? 'Acknowledged' : 'Acknowledge'}
        </button>
        <Link to={`/sites/${alert.siteId}`} className="btn btn-secondary">
          Open site
        </Link>
      </div>
    </aside>
  )
}
