import { useState } from 'react'

type RowStatus = 'Valid' | 'Missing' | 'Out of range'

const previewRows: { parameter: string; value: string; unit: string; status: RowStatus }[] = [
  { parameter: 'pH', value: '7.2', unit: 'pH', status: 'Valid' },
  { parameter: 'Total suspended solids', value: '[value]', unit: 'mg/L', status: 'Missing' },
  { parameter: 'Turbidity', value: '[value]', unit: 'NTU', status: 'Out of range' },
]

export function DataUpload() {
  const [step, setStep] = useState(1)

  return (
    <div className="page">
      <div className="page-title-row">
        <div>
          <h1>Upload Monitoring Data</h1>
          <p className="subtitle">Illustrative sample data</p>
        </div>
      </div>

      <div className="stepper">
        {[1, 2, 3].map((n) => (
          <button
            key={n}
            type="button"
            className={`step ${step >= n ? 'done' : ''} ${step === n ? 'current' : ''}`}
            onClick={() => setStep(n)}
          >
            {n} {n === 1 ? 'Upload' : n === 2 ? 'Validate' : 'Predict'}
          </button>
        ))}
      </div>

      <div className="two-col upload-layout">
        <section className="card">
          <label className="field-label">Mining site</label>
          <select className="select full" defaultValue="01">
            <option value="01">Mine Site 01</option>
            <option value="02">Mine Site 02</option>
          </select>
          <label className="field-label">Record type</label>
          <select className="select full" defaultValue="daily">
            <option value="daily">Daily monitoring</option>
            <option value="event">Event record</option>
          </select>

          <div className="dropzone">
            <p>Drop a CSV or Excel file here</p>
            <p className="subtitle">or enter a record manually</p>
            <button type="button" className="btn btn-secondary">
              Browse files
            </button>
          </div>
        </section>

        <section className="card">
          <h2>Validation preview</h2>
          <p className="warn-text">2 issues to fix before saving</p>
          <table className="data-table">
            <thead>
              <tr>
                <th>Parameter</th>
                <th>Value</th>
                <th>Unit</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {previewRows.map((row) => (
                <tr key={row.parameter}>
                  <td>{row.parameter}</td>
                  <td>{row.value}</td>
                  <td>{row.unit}</td>
                  <td>
                    <StatusPill status={row.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="toolbar end">
            <button type="button" className="btn btn-secondary" onClick={() => setStep(2)}>
              Fix and re-validate
            </button>
            <button type="button" className="btn btn-primary" onClick={() => setStep(3)}>
              Save and run prediction
            </button>
          </div>
          {step === 3 && (
            <div className="callout success">
              Prediction queued: Random Forest risk 0.82 (High) · LSTM exceedance probability 0.88
            </div>
          )}
        </section>
      </div>
    </div>
  )
}

function StatusPill({ status }: { status: RowStatus }) {
  const cls =
    status === 'Valid' ? 'pill ok' : status === 'Missing' ? 'pill bad' : 'pill warn'
  return <span className={cls}>{status}</span>
}
