import React from 'react'
import { Line } from 'react-chartjs-2'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Legend,
  Tooltip,
} from 'chart.js'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Legend, Tooltip)

export default function Chart({ rows }: { rows: any[] }) {
  if (!rows.length) return null
  const labels = rows.map(r => r.date)
  const cost = rows.map(r => r.predicted_cost)
  const tavg = rows.map(r => r.tavg)

  const data = {
    labels,
    datasets: [
      {
        label: 'Predicted Cost',
        data: cost,
        yAxisID: 'y',
        borderColor: '#1976d2',
        backgroundColor: 'rgba(25,118,210,0.1)',
        fill: false,
        tension: 0.2,
      },
      {
        label: 'Avg Temperature (°C)',
        data: tavg,
        yAxisID: 'y1',
        borderColor: '#e57373',
        backgroundColor: 'rgba(229,115,115,0.1)',
        fill: false,
        tension: 0.2,
      },
    ],
  }

  const options = {
    responsive: true,
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: { position: 'top' },
      tooltip: {
        enabled: true,
        callbacks: {
          label: function(context: any) {
            const label = context.dataset.label || ''
            const value = context.parsed.y
            if (label === 'Predicted Cost') {
              return `${label}: $${value.toFixed(2)}`
            }
            if (label.includes('Temperature')) {
              return `${label}: ${value.toFixed(2)} °C`
            }
            return `${label}: ${value}`
          }
        }
      },
    },
    scales: {
      y: {
        type: 'linear',
        display: true,
        position: 'left',
        title: { display: true, text: 'Predicted Cost' },
      },
      y1: {
        type: 'linear',
        display: true,
        position: 'right',
        grid: { drawOnChartArea: false },
        title: { display: true, text: 'Avg Temperature (°C)' },
      },
    },
  }

  return (
    <div style={{ margin: '32px 0' }}>
      <Line data={data} options={options} height={80} />
    </div>
  )
}
