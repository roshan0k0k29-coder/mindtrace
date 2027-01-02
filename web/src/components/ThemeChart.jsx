import { useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

const COLORS = ['#79bba6', '#e3ad72', '#b4a7e4', '#87a6d7', '#d28e9a', '#91b37d', '#bd9b76']

function weekStart(timestamp) {
  const date = new Date(timestamp)
  date.setUTCHours(0, 0, 0, 0)
  date.setUTCDate(date.getUTCDate() - ((date.getUTCDay() + 6) % 7))
  return date.toISOString().slice(0, 10)
}

function getPeriod(timestamp, period) {
  return period === 'month' ? timestamp.slice(0, 7) : weekStart(timestamp)
}

function labelFor(key, period) {
  const value = period === 'month' ? `${key}-01T00:00:00Z` : `${key}T00:00:00Z`
  return new Intl.DateTimeFormat('en', period === 'month' ? { month: 'short', year: '2-digit', timeZone: 'UTC' } : { month: 'short', day: 'numeric', timeZone: 'UTC' }).format(new Date(value))
}

export default function ThemeChart({ findings }) {
  const [period, setPeriod] = useState('week')
  const themes = [...new Set(findings.map((finding) => finding.theme).filter(Boolean))]
  const rows = useMemo(() => {
    const groups = new Map()
    findings.forEach((finding) => {
      if (!finding.timestamp) return
      const key = getPeriod(finding.timestamp, period)
      if (!groups.has(key)) groups.set(key, { period: key, label: labelFor(key, period) })
      const row = groups.get(key)
      row[finding.theme] = (row[finding.theme] || 0) + 1
    })
    return [...groups.values()].sort((a, b) => a.period.localeCompare(b.period))
  }, [findings, period])

  return <section className="panel chart-panel"><div className="panel-heading"><div><div className="panel-kicker">FINDINGS BY THEME</div><h2>Theme frequency</h2></div><div className="period-toggle" aria-label="Theme frequency period"><button className={period === 'week' ? 'active' : ''} onClick={() => setPeriod('week')}>Week</button><button className={period === 'month' ? 'active' : ''} onClick={() => setPeriod('month')}>Month</button></div></div><p className="panel-subtitle">Finding counts across each {period}</p><div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><BarChart data={rows} margin={{ top: 8, right: 5, left: -18, bottom: 0 }} barSize={27}><CartesianGrid vertical={false} stroke="#344339" strokeDasharray="3 5" /><XAxis dataKey="label" axisLine={false} tickLine={false} tick={{ fill: '#b9c5ba', fontSize: 11 }} /><YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: '#aab7ab', fontSize: 10 }} /><Tooltip cursor={{ fill: '#2b3930' }} contentStyle={{ border: '1px solid #405143', background: '#202c25', color: '#e2eae3', borderRadius: 8, fontSize: 11 }} />{themes.map((theme, index) => <Bar key={theme} dataKey={theme} name={theme} stackId="themes" fill={COLORS[index % COLORS.length]} radius={index === themes.length - 1 ? [5, 5, 0, 0] : undefined} />)}</BarChart></ResponsiveContainer></div><div className="chart-legend">{themes.map((theme, index) => <span key={theme}><i style={{ backgroundColor: COLORS[index % COLORS.length] }} />{theme}</span>)}</div></section>
}
