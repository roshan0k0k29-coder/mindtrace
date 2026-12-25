import { useMemo } from 'react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

const PHRASES = ['overwhelmed', "can't keep up", 'cannot keep up']

function countMentions(text) {
  const lower = text.toLowerCase()
  return PHRASES.reduce((total, phrase) => total + lower.split(phrase).length - 1, 0)
}

function weekStart(timestamp) {
  const date = new Date(timestamp)
  date.setUTCHours(0, 0, 0, 0)
  date.setUTCDate(date.getUTCDate() - ((date.getUTCDay() + 6) % 7))
  return date.toISOString().slice(0, 10)
}

export default function StressRateChart({ messages, stressRate }) {
  const points = useMemo(() => {
    if (stressRate?.length) return stressRate
    const weeks = new Map()
    messages.forEach((message) => {
      const key = weekStart(message.timestamp)
      const words = message.text.trim().split(/\s+/).filter(Boolean).length
      const current = weeks.get(key) || { period: key, week: new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', timeZone: 'UTC' }).format(new Date(`${key}T00:00:00Z`)), mentions: 0, words: 0 }
      current.mentions += countMentions(message.text)
      current.words += words
      weeks.set(key, current)
    })
    return [...weeks.values()].sort((a, b) => a.period.localeCompare(b.period)).map((item) => ({ ...item, rate: item.words ? Number((item.mentions * 1000 / item.words).toFixed(2)) : 0 }))
  }, [messages, stressRate])
  const available = Boolean(stressRate?.length || messages.length)

  return <section className="panel metric-panel"><div className="panel-heading"><div><div className="panel-kicker">STRESS LANGUAGE</div><h2>Phrase mentions per 1,000 words</h2></div><span className="sample-tag">{stressRate?.length ? 'API DATA' : 'DEMO PROXY'}</span></div><p className="panel-subtitle">Weekly mentions of “overwhelmed” and “can’t keep up”</p>{available ? <div className="small-chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={points} margin={{ top: 12, right: 8, left: -18, bottom: 0 }}><defs><linearGradient id="stressFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#d5aa72" stopOpacity={0.35} /><stop offset="95%" stopColor="#d5aa72" stopOpacity={0.02} /></linearGradient></defs><CartesianGrid vertical={false} stroke="#344339" strokeDasharray="3 5" /><XAxis dataKey="week" axisLine={false} tickLine={false} tick={{ fill: '#b9c5ba', fontSize: 10 }} /><YAxis allowDecimals axisLine={false} tickLine={false} tick={{ fill: '#aab7ab', fontSize: 10 }} /><Tooltip contentStyle={{ border: '1px solid #405143', background: '#202c25', color: '#e2eae3', borderRadius: 8, fontSize: 11 }} /><Area type="monotone" dataKey={stressRate?.length ? 'rate' : 'rate'} name="Mentions per 1,000 words" stroke="#d5aa72" fill="url(#stressFill)" strokeWidth={2} /></AreaChart></ResponsiveContainer></div> : <div className="metric-empty">The current API and sample review don’t provide message text or a stress-language series for this patient.</div>}<p className="metric-note">{stressRate?.length ? 'API-supplied rate.' : 'Simple phrase count from synthetic messages only; not an ML or clinical measure.'}</p></section>
}
