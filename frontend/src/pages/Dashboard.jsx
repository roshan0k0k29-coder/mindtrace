import { motion } from 'motion/react'
import { useNavigate } from 'react-router-dom'
import {
  Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { Link } from 'react-router-dom'
import {
  ArrowRight, ArrowUpRight, AudioLines, FileCheck2, FileText, MessagesSquare, Sparkles,
  Upload, UsersRound,
} from 'lucide-react'
import { activity, conversations, patients } from '../data/mockData'
import { Avatar, Button, PageHeading } from '../components/ui'

const now = new Date()

const sentimentTrend = [
  { day: 'Mon', positive: 56, neutral: 27, negative: 17 },
  { day: 'Tue', positive: 63, neutral: 22, negative: 15 },
  { day: 'Wed', positive: 54, neutral: 31, negative: 15 },
  { day: 'Thu', positive: 72, neutral: 18, negative: 10 },
  { day: 'Fri', positive: 66, neutral: 24, negative: 10 },
  { day: 'Sat', positive: 78, neutral: 15, negative: 7 },
  { day: 'Sun', positive: 73, neutral: 19, negative: 8 },
]

const distribution = [
  { name: 'Positive', value: 63, color: '#477f7b' },
  { name: 'Neutral', value: 25, color: '#9abbb1' },
  { name: 'Needs attention', value: 12, color: '#cda895' },
]

const metrics = [
  { label: 'Total patients', value: '128', change: '+12%', hint: 'vs. last month', icon: UsersRound, color: 'purple', link: '/patients' },
  { label: 'Total uploads', value: '342', change: '+8.2%', hint: 'vs. last month', icon: Upload, color: 'blue', link: '/uploads' },
  { label: 'Conversations', value: '286', change: '+18.4%', hint: 'vs. last month', icon: MessagesSquare, color: 'amber', link: '/conversations' },
  { label: 'Completed analyses', value: '248', change: '+14.6%', hint: 'vs. last month', icon: FileCheck2, color: 'green', link: '/insights' },
]

function ActivityIcon({ name }) {
  const iconMap = { Sparkles, Upload, Check: FileCheck2, UserPlus: UsersRound }
  const Component = iconMap[name] || FileText
  return <Component size={16} strokeWidth={1.9} />
}

function MetricCard({ metric, index }) {
  const IconComponent = metric.icon
  const statTint = metric.color === 'purple' ? 'violet' : metric.color === 'amber' ? 'peach' : metric.color
  return (
    <motion.div className={`metric-card dashboard-stat-card stat-${statTint}`} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: index * 0.06 }}>
      <div className="metric-top"><span>{metric.label}</span><span className={`metric-icon metric-icon-${metric.color}`}><IconComponent size={17} strokeWidth={1.8} /></span></div>
      <div className="metric-value-row"><strong>{metric.value}</strong><span className="metric-change"><ArrowUpRight size={13} />{metric.change}</span></div>
      <div className="metric-bottom"><span>{metric.hint}</span><Link to={metric.link} aria-label={`View ${metric.label}`}><ArrowRight size={15} /></Link></div>
    </motion.div>
  )
}

export default function Dashboard() {
  const navigate = useNavigate()
  const greeting = now.getHours() < 12 ? 'Good morning' : now.getHours() < 18 ? 'Good afternoon' : 'Good evening'
  const dateLabel = new Intl.DateTimeFormat('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' }).format(now).toUpperCase()
  return (
    <div className="dashboard-page">
      <div className="dashboard-welcome">
        <img className="dashboard-welcome-logo" src="/logo.svg" alt="" aria-hidden="true" />
        <PageHeading eyebrow={dateLabel} title={`${greeting}, Alex`} description="Here’s what’s happening with your practice today." />
        <Button icon="Plus" onClick={() => navigate('/uploads')}>New upload</Button>
      </div>
      <div className="metrics-grid stats-grid">
        {metrics.map((metric, index) => <MetricCard key={metric.label} metric={metric} index={index} />)}
      </div>
      <div className="dashboard-main-grid dashboard-grid">
        <section className="surface sentiment-card panel">
          <div className="surface-heading">
            <div><div className="section-title">Sentiment overview <span className="info-dot">i</span></div><p>Conversation sentiment across your practice</p></div>
            <button className="select-button">This week <span>⌄</span></button>
          </div>
          <div className="chart-summary"><strong>72.4%</strong><span className="positive-chip"><ArrowUpRight size={13} /> 8.2%</span><span className="chart-summary-note">positive sentiment</span></div>
          <div className="sentiment-chart">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={sentimentTrend} margin={{ top: 8, right: 5, bottom: 0, left: -22 }}>
                <defs>
                  <linearGradient id="positiveFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#477f7b" stopOpacity={0.24} /><stop offset="100%" stopColor="#477f7b" stopOpacity={0} /></linearGradient>
                </defs>
                <CartesianGrid vertical={false} stroke="#f0eef5" strokeDasharray="3 5" />
                <XAxis dataKey="day" axisLine={false} tickLine={false} tick={{ fill: '#9a98ad', fontSize: 13 }} dy={9} />
                <YAxis axisLine={false} tickLine={false} tick={{ fill: '#aaa8b8', fontSize: 12 }} ticks={[0, 25, 50, 75, 100]} tickFormatter={(value) => `${value}%`} />
                <Tooltip contentStyle={{ border: '1px solid #eeebf5', borderRadius: 10, boxShadow: '0 6px 24px rgba(39,30,72,.08)', fontSize: 14 }} />
                <Area type="monotone" dataKey="positive" stroke="#477f7b" strokeWidth={2.4} fill="url(#positiveFill)" activeDot={{ r: 4, strokeWidth: 2, fill: '#fff' }} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className="chart-legend"><span><i className="legend-purple" /> Positive</span><span><i className="legend-lilac" /> Neutral</span><span><i className="legend-coral" /> Needs attention</span><Link to="/sentiment">View report <ArrowRight size={13} /></Link></div>
        </section>
        <section className="surface distribution-card panel">
          <div className="surface-heading"><div><div className="section-title">Sentiment distribution</div><p>Across 42 conversations</p></div><button className="more-button" aria-label="More options">···</button></div>
          <div className="distribution-chart">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={distribution} dataKey="value" nameKey="name" innerRadius={61} outerRadius={82} paddingAngle={5} stroke="none" startAngle={90} endAngle={-270}>
                  {distribution.map((entry) => <Cell key={entry.name} fill={entry.color} />)}
                </Pie>
                <Tooltip formatter={(value) => `${value}%`} contentStyle={{ border: '1px solid #eeebf5', borderRadius: 10, fontSize: 14 }} />
              </PieChart>
            </ResponsiveContainer>
            <div className="donut-label"><strong>42</strong><span>sessions</span></div>
          </div>
          <div className="distribution-legend">
            {distribution.map((item) => <div key={item.name}><span><i style={{ background: item.color }} />{item.name}</span><strong>{item.value}%</strong></div>)}
          </div>
          <Link to="/sentiment" className="text-link distribution-link">Explore sentiment <ArrowRight size={14} /></Link>
        </section>
      </div>
      <div className="dashboard-bottom-grid dashboard-grid lower-grid">
        <section className="surface activity-card panel activity-panel">
          <div className="surface-heading"><div><div className="section-title">Recent activity</div><p>Your latest workspace updates</p></div><button className="more-button" aria-label="More options">···</button></div>
          <div className="activity-list">
            {activity.map((item) => <div className="activity-row" key={item.title}><span className={`activity-icon activity-${item.tone}`}><ActivityIcon name={item.icon} /></span><div className="activity-detail"><strong>{item.title}</strong><span>{item.detail}</span></div><time>{item.time}</time></div>)}
          </div>
          <Link to="/jobs" className="text-link">View all activity <ArrowRight size={14} /></Link>
        </section>
        <section className="surface conversation-card panel">
          <div className="surface-heading"><div><div className="section-title">Recent conversations</div><p>Sessions ready for your attention</p></div><Link to="/conversations" className="text-link">View all <ArrowRight size={13} /></Link></div>
          <div className="conversation-list">
            {conversations.slice(0, 3).map((conversation, index) => {
              const patient = patients.find((item) => item.id === conversation.patientId)
              return <Link to={`/conversations/${conversation.id}`} className="conversation-row" key={conversation.id}>
                <Avatar initials={patient?.initials} color={patient?.color} size="sm" />
                <div className="conversation-person"><strong>{conversation.patient}</strong><span>{conversation.name.split(' · ')[1]}</span></div>
                <div className="conversation-meta"><span className={`sentiment-score ${index === 2 ? 'score-calm' : ''}`}>{conversation.sentiment}</span><span>{conversation.date.split(',')[0]}</span></div>
                <ArrowRight className="conversation-arrow" size={15} />
              </Link>
            })}
          </div>
          <Link to="/uploads" className="upload-cta"><span className="upload-cta-icon"><AudioLines size={18} /></span><span><strong>Have a new session recording?</strong><small>Upload it to get started with an analysis.</small></span><ArrowRight size={16} /></Link>
        </section>
      </div>
    </div>
  )
}
