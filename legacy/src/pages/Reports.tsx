import { recentReports, sites } from '../data/mockData'

export function Reports() {
  return (
    <div className="page">
      <div className="page-title-row">
        <div>
          <h1>Reports</h1>
          <p className="subtitle">Illustrative sample data</p>
        </div>
      </div>

      <div className="two-col">
        <section className="card">
          <h2>Generate a report</h2>
          <label className="field-label">Mining site</label>
          <select className="select full">
            {sites.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
            <option value="all">All sites</option>
          </select>
          <label className="field-label">Period</label>
          <select className="select full" defaultValue="sep">
            <option value="sep">September 2025</option>
            <option value="q3">Q3 2025</option>
          </select>
          <label className="field-label">Format</label>
          <div className="radio-row">
            <label>
              <input type="radio" name="format" defaultChecked /> PDF
            </label>
            <label>
              <input type="radio" name="format" /> Excel
            </label>
          </div>
          <fieldset className="checkbox-group">
            <legend>Include</legend>
            <label>
              <input type="checkbox" defaultChecked /> Risk summary
            </label>
            <label>
              <input type="checkbox" defaultChecked /> Forecast charts
            </label>
            <label>
              <input type="checkbox" defaultChecked /> Top risk factors
            </label>
            <label>
              <input type="checkbox" defaultChecked /> Alert history
            </label>
          </fieldset>
          <button type="button" className="btn btn-primary">
            Generate report
          </button>
        </section>

        <section className="card">
          <h2>Recent reports</h2>
          <ul className="report-list">
            {recentReports.map((r) => (
              <li key={r.id}>
                <div>
                  <strong>{r.title}</strong>
                  <span>{r.generated}</span>
                </div>
                <span className="format-tag">{r.format}</span>
                <button type="button" className="btn btn-ghost">
                  Download
                </button>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  )
}
