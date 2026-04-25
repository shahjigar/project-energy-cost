import React, { useState, useEffect } from 'react'
import axios from 'axios'
import Chart from './Chart'

type Row = {
  date: string
  tavg: number
  tmin: number
  tmax: number
  HDD: number
  CDD: number
  predicted_cost: number
}

export default function App() {
  const today = new Date()
  const startDefault = new Date(today.getFullYear(), today.getMonth(), today.getDate() + 1).toISOString().slice(0, 10)
  const endDefault = new Date(today.getFullYear(), today.getMonth(), today.getDate() + 30).toISOString().slice(0, 10)

  const [start, setStart] = useState<string>(startDefault)
  const [end, setEnd] = useState<string>(endDefault)
  const [rows, setRows] = useState<Row[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [darkMode, setDarkMode] = useState(false)

  useEffect(() => {
    document.body.classList.toggle('dark-theme', darkMode)
  }, [darkMode])

  async function fetchPredictions() {
    setLoading(true)
    setError(null)
    try {
      const res = await axios.get('/api/predictions', { params: { start, end, method: 'climatology' } })
      setRows(res.data.predictions)
    } catch (e) {
      setError('Failed to fetch predictions')
    } finally {
      setLoading(false)
    }
  }

  function downloadCSV() {
    if (!rows.length) return
    const headers = Object.keys(rows[0]).join(',')
    const csv = [headers]
      .concat(rows.map(r => Object.values(r).join(',')))
      .join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'predictions.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="container">
      <button
        className="theme-toggle"
        onClick={() => setDarkMode(!darkMode)}
        title={darkMode ? 'Switch to light mode' : 'Switch to dark mode'}
      >
        <span className={`bulb ${darkMode ? 'bulb-on' : 'bulb-off'}`}>💡</span>
      </button>
      <h1>Energy Cost Dashboard</h1>
      <div className="controls">
        <label>Start: <input type="date" value={start} onChange={e => setStart(e.target.value)} /></label>
        <label>End: <input type="date" value={end} onChange={e => setEnd(e.target.value)} /></label>
        <button onClick={fetchPredictions} disabled={loading}>Fetch</button>
        <button onClick={downloadCSV} disabled={!rows.length}>Download CSV</button>
      </div>
      {error && <div className="error">{error}</div>}
      {loading && <div>Loading...</div>}
      {rows.length > 0 && (
        <>
          <div className="total-cost">
            Total Predicted Cost: ${rows.reduce((sum, r) => sum + r.predicted_cost, 0).toFixed(2)}
          </div>
          <Chart rows={rows} />
          <table>
            <thead>
              <tr><th>Date</th><th>tavg</th><th>Heating Degree Days</th><th>Cooling Degree Days</th><th>Predicted Cost</th></tr>
            </thead>
            <tbody>
              {rows.map(r => (
                <tr key={r.date}>
                  <td>{r.date}</td>
                  <td>{Number(r.tavg).toFixed(2)}</td>
                  <td>{Number(r.HDD).toFixed(2)}</td>
                  <td>{Number(r.CDD).toFixed(2)}</td>
                  <td>{Number(r.predicted_cost).toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  )
}
