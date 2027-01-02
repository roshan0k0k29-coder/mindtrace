import { useMemo, useState } from 'react'
import ThemeChart from './ThemeChart.jsx'
import SentimentTrendChart from './SentimentTrendChart.jsx'
import StressRateChart from './StressRateChart.jsx'
import LifeEventTimeline from './LifeEventTimeline.jsx'
import FindingsList from './FindingsList.jsx'
import FindingDetail from './FindingDetail.jsx'

function reviewDate(value) {
  return new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }).format(new Date(value))
}

export default function Dashboard({ patient, review, onSelectReview, onNewReview }) {
  const [selectedId, setSelectedId] = useState('')
  const [filter, setFilter] = useState('all')
  const findings = review?.findings || []
  const themeCounts = review?.themeCounts || []
  const messages = review?.messages || []
  const lifeEvents = review?.lifeEvents || []
  const themes = [...new Set(findings.map((finding) => finding.theme).filter(Boolean))]
  const filteredFindings = useMemo(() => findings.filter((finding) => filter === 'all' || finding.theme === filter), [findings, filter])
  const selected = filteredFindings.find((finding, index) => (finding.id || `${finding.message_id}-${index}`) === selectedId) ?? filteredFindings[0]
  const dated = findings.filter((item) => item.timestamp)
  const range = dated.length ? `${reviewDate(dated.reduce((min, item) => item.timestamp < min ? item.timestamp : min, dated[0].timestamp))} – ${reviewDate(dated.reduce((max, item) => item.timestamp > max ? item.timestamp : max, dated[0].timestamp))}` : 'No date range available'
  const apiReview = patient.source === 'api' || review?.source === 'api'

  function selectReview(id) {
    onSelectReview(id)
    setSelectedId('')
    setFilter('all')
  }

  return <section className="page-content">
    <div className="eyebrow">PATIENT / {apiReview ? 'INSIGHT HISTORY' : 'SAVED REVIEW HISTORY'}</div>
    <div className="page-heading dashboard-heading"><div><h1>{patient.label}</h1><p>Review saved insights for this patient or prepare a new conversation review.</p></div><button className="primary-button" onClick={onNewReview}>＋ New review</button></div>
    <section className="panel history-panel"><div className="history-heading"><div><div className="panel-kicker">PATIENT HISTORY</div><h2>{apiReview ? 'Saved insights' : 'Saved reviews'}</h2></div><span className="result-count">{patient.reviews.length} {apiReview ? 'insights' : patient.reviews.length === 1 ? 'review' : 'reviews'}</span></div>
      {patient.reviews.length ? <div className="history-list">{patient.reviews.map((item) => <button key={item.id} className={`history-item ${review?.id === item.id ? 'active' : ''}`} onClick={() => selectReview(item.id)}><span className="history-calendar">▣</span><span className="history-copy"><strong>{item.title}</strong><small>{reviewDate(item.createdAt)}{item.demoLabel ? ` · ${item.demoLabel}` : item.sample ? ' · Synthetic sample' : ''}</small></span><span className="history-findings">{item.findings.length} {apiReview ? 'evidence items' : 'findings'}</span><span className="history-arrow">→</span></button>)}</div> : <div className="history-empty"><span className="history-calendar">▣</span><div><strong>{apiReview ? 'No insights returned for this patient' : 'No saved reviews yet'}</strong><p>{apiReview ? 'The API has not returned saved insight records yet.' : 'New reviews will appear here after analysis is connected.'}</p></div></div>}
    </section>
    {review ? <>
      <div className="review-heading"><div><div className="eyebrow">REVIEW DETAILS</div><h2>{review.title}</h2><p>{reviewDate(review.createdAt)} · {range}</p></div><span className="review-badge">{review.demoLabel || (review.sample ? 'SAMPLE REVIEW' : apiReview ? 'API INSIGHT PERIOD' : 'SAVED REVIEW')}</span></div>
      <div className="summary-strip"><div className="summary-main"><span className="summary-icon">✳</span><div><strong>{review.summary || 'Theme patterns, with the original context close by.'}</strong><p>{apiReview ? `Analysis model: ${review.model || 'not supplied by API'}. Open an evidence item below to inspect its available source details.` : 'Explore these findings and open any item to read its full source message.'}</p></div></div><div className="summary-metric"><span>FINDINGS</span><strong>{findings.length.toString().padStart(2, '0')}</strong></div><div className="summary-metric"><span>THEMES</span><strong>{themeCounts.filter((item) => item.count).length.toString().padStart(2, '0')}</strong></div></div>
      <div className="overview-grid"><ThemeChart findings={findings} /><SentimentTrendChart findings={findings} sentimentTrend={review.sentimentTrend} /></div>
      <div className="insight-grid"><StressRateChart messages={messages} stressRate={review.stressRate} /><LifeEventTimeline events={lifeEvents} /></div>
      <section className="panel findings-panel full-findings-panel"><div className="panel-heading"><div><div className="panel-kicker">EVIDENCE FROM THIS REVIEW</div><h2>Findings and source messages</h2></div><span className="result-count">{filteredFindings.length} entries</span></div><div className="filter-row" aria-label="Filter findings by theme">{['all', ...themes].map((item) => <button key={item} onClick={() => setFilter(item)} className={filter === item ? 'filter-chip selected' : 'filter-chip'}>{item === 'all' ? 'All themes' : item}</button>)}</div><div className="findings-columns"><span>THEME / EXCERPT</span><span>SENTIMENT</span><span>DATE</span></div><FindingsList findings={filteredFindings} selectedId={selectedId} onSelect={setSelectedId} /></section>
      {selected && <FindingDetail finding={selected} />}
    </> : <section className="panel no-review-panel"><div className="empty-symbol">✳</div><h2>This patient doesn’t have a saved review yet.</h2><p>After the API pipeline processes an upload and returns insights, they’ll appear in this patient’s history.</p><button className="secondary-button" onClick={onNewReview}>Prepare a conversation</button><div className="demo-explain">Upload and analysis availability depends on the backend job worker.</div></section>}
    <footer className="page-foot"><span>MindTrace</span><span>Supplementary reference only · Not a diagnostic tool</span><span>{apiReview ? 'API data; some fields may be unavailable' : 'Synthetic sample data'}</span></footer>
  </section>
}
