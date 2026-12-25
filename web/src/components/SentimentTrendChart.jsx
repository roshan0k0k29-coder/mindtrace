import { useMemo } from 'react'
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

const WEIGHT = { positive: 1, neutral: 0, negative: -1, mixed: 0 }

function weekStart(timestamp) {
  const date = new Date(timestamp)
  date.setUTCHours(0, 0, 0, 0)
  date.setUTCDate(date.getUTCDate() - ((date.getUTCDay() + 6) % 7))
  return date.toISOString().slice(0, 10)
}

export default function SentimentTrendChart({ findings, sentimentTrend }) {
  const hasLabels = findings.some((finding) => Object.hasOwn(WEIGHT, finding.sentiment))
  const points = useMemo(() => {
    if (sentimentTrend?.length) return sentimentTrend
    const weeks = new Map()
    findings.filter((finding) => Object.hasOwn(WEIGHT, finding.sentiment) && finding.timestamp).forEach((finding) => {
      const key = weekStart(finding.timestamp)
      if (!weeks.has(key)) weeks.set(key, [])
      weeks.get(key).push(WEIGHT[finding.sentiment])
    })
    return [...weeks.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([week, scores]) => ({
      week: new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', timeZone: 'UTC' }).format(new Date(`${week}T00:00:00Z`)),
      balance: Number((scores.reduce((sum, score) => sum + score, 0) / scores.length).toFixed(2)),
    }))
  }, [findings, sentimentTrend])
  const available = Boolean(sentimentTrend?.length || hasLabels)

  return <section className="panel metric-panel"><div className="panel-heading"><div><div className="panel-kicker">SENTIMENT TREND</div><h2>Weekly sentiment</h2></div><span className="sample-tag">{sentimentTrend?.length ? 'API DATA' : 'DEMO PROXY'}</span></div>{sentimentTrend?.length ? <p className="panel-subtitle">Message-level scores returned by the API</p> : <p className="panel-subtitle">Average finding label balance, from negative (−1) to positive (+1)</p>}{available ? <div className="small-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={points} margin={{ top: 12, right: 8, left: -18, bottom: 0 }}><CartesianGrid vertical={false} stroke="#344339" strokeDasharray="3 5" /><XAxis dataKey="week" axisLine={false} tickLine={false} tick={{ fill: '#b9c5ba', fontSize: 10 }} /><YAxis domain={[-1, 1]} ticks={[-1, 0, 1]} axisLine={false} tickLine={false} tick={{ fill: '#aab7ab', fontSize: 10 }} /><ReferenceLine y={0} stroke="#58675a" /><Tooltip contentStyle={{ border: '1px solid #405143', background: '#202c25', color: '#e2eae3', borderRadius: 8, fontSize: 11 }} /><Line type="monotone" dataKey={sentimentTrend?.length ? 'score' : 'balance'} name="Sentiment balance" stroke="#8fc7a0" strokeWidth={2.5} dot={{ r: 3, fill: '#8fc7a0', strokeWidth: 0 }} activeDot={{ r: 5 }} /></LineChart></ResponsiveContainer></div> : <div className="metric-empty">The current insights response doesn’t include the message-level sentiment scores needed for this trend.</div>}<p className="metric-note">{sentimentTrend?.length ? 'API-supplied trend.' : 'Sample proxy from finding labels only; this is not the Hugging Face message-level trend.'}</p></section>
}
