import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { classificationModels } from '../data/mockData'

export function ModelComparison() {
  const f1Data = classificationModels.map((m) => ({ name: m.name.replace(' ', '\n'), f1: m.f1 }))

  return (
    <div className="page">
      <div className="page-title-row">
        <div>
          <h1>Model Comparison</h1>
          <p className="subtitle">Sample metrics. Replace with your experiment results.</p>
        </div>
        <div className="toolbar">
          <button type="button" className="btn btn-secondary">
            Retrain models
          </button>
          <button type="button" className="btn btn-primary">
            Deploy selected
          </button>
        </div>
      </div>

      <section className="card">
        <h2>Classification models</h2>
        <table className="data-table">
          <thead>
            <tr>
              <th>Model</th>
              <th>Accuracy</th>
              <th>Precision</th>
              <th>Recall</th>
              <th>F1-score</th>
              <th>ROC-AUC</th>
            </tr>
          </thead>
          <tbody>
            {classificationModels.map((m) => (
              <tr key={m.name} className={m.best ? 'row-best' : ''}>
                <td>
                  <strong>{m.name}</strong>
                  {m.best && <span className="best-tag">Best</span>}
                  <div className="subtitle">{m.tag}</div>
                </td>
                <td>{m.accuracy.toFixed(2)}</td>
                <td>{m.precision.toFixed(2)}</td>
                <td>{m.recall.toFixed(2)}</td>
                <td>{m.f1.toFixed(2)}</td>
                <td>{m.rocAuc.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <div className="two-col">
        <section className="card">
          <h2>F1-score comparison</h2>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={f1Data} layout="vertical" margin={{ left: 8, right: 24 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" domain={[0, 1]} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 10 }} />
                <Tooltip formatter={(v) => (typeof v === 'number' ? v.toFixed(2) : v)} />
                <Bar dataKey="f1" fill="#0f766e" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ul className="simple-metrics">
            {classificationModels.map((m) => (
              <li key={m.name}>
                {m.name} <strong>{m.f1.toFixed(2)}</strong>
              </li>
            ))}
          </ul>
        </section>

        <section className="card">
          <h2>LSTM forecaster</h2>
          <p className="subtitle">Time-series model, evaluated by error</p>
          <div className="lstm-metrics">
            <div>
              <span>RMSE</span>
              <strong>4.2 mg/L</strong>
            </div>
            <div>
              <span>MAE</span>
              <strong>3.1 mg/L</strong>
            </div>
          </div>
          <p className="subtitle">
            Deployed for 7-day TSS and tailings-level exceedance forecasts at all monitored sites.
          </p>
        </section>
      </div>
    </div>
  )
}
