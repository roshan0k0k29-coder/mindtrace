import { useMemo, useState } from 'react'
import ThemeChart from './ThemeChart.jsx'
import FindingsList from './FindingsList.jsx'
import FindingDetail from './FindingDetail.jsx'

function reviewDate(value) {
  return new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', year: 'numeric' }).format(new Date(value))
}

export default function Dashboard({ patient, review, onSelectReview, onNewReview, onAddPatient }) {
  const [selectedId, setSelectedId] = useState('')
  const [filter, setFilter] = useState('all')
  const findings = review?.findings || []
  const themeCounts = review?.themeCounts || []
  const filteredFindings = useMemo(() => findings.filter((finding) => filter === 'all' || finding.theme === filter), [findings, filter])
  const selected = filteredFindings.find((finding) => `${finding.message_id}-${findings.indexOf(finding)}` === selectedId) ?? filteredFindings[0]
  const range = findings.length ? `${reviewDate(findings.reduce((min, item) => item.timestamp < min ? item.timestamp : min, findings[0].timestamp))} – ${reviewDate(findings.reduce((max, item) => item.timestamp > max ? item.timestamp : max, findings[0].timestamp))}` : 'No review selected'

  function selectReview(id) {
    onSelectReview(id)
    setSelectedId('')
    setFilter('all')
  }

  return <section className="page-content">
    <div className="eyebrow">PATIENT / SAVED REVIEW HISTORY</div>
    <div className="page-heading dashboard-heading"><div><h1>{patient.label}</h1><p>Review saved analyses for this patient or prepare a new conversation review.</p></div><button className="primary-button" onClick={onNewReview}>＋ New review</button></div>
    <section className="panel history-panel"><div className="history-heading"><div><div className="panel-kicker">PATIENT HISTORY</div><h2>Saved reviews</h2></div><span className="result-count">{patient.reviews.length} {patient.reviews.length === 1 ? 'review' : 'reviews'}</span></div>
      {patient.reviews.length ? <div className="history-list">{patient.reviews.map((item) => <button key={item.id} className={`history-item ${review?.id === item.id ? 'active' : ''}`} onClick={() => selectReview(item.id)}><span className="history-calendar">▣</span><span className="history-copy"><strong>{item.title}</strong><small>{reviewDate(item.createdAt)}{item.sample ? ' · Synthetic sample' : ''}</small></span><span className="history-findings">{item.findings.length} findings</span><span className="history-arrow">→</span></button>)}</div> : <div className="history-empty"><span className="history-calendar">▣</span><div><strong>No saved reviews yet</strong><p>New reviews will appear here after analysis is connected.</p></div><button className="text-button" onClick={onNewReview}>Prepare a conversation →</button></div>}
    </section>
    {review ? <>
      <div className="review-heading"><div><div className="eyebrow">REVIEW DETAILS</div><h2>{review.title}</h2><p>{reviewDate(review.createdAt)} · {range}</p></div><span className="review-badge">{review.sample ? 'SAMPLE REVIEW' : 'SAVED REVIEW'}</span></div>
      <div className="summary-strip"><div className="summary-main"><span className="summary-icon">✳</span><div><strong>Theme patterns, with the original context close by.</strong><p>Explore these findings and open any item to read its full source message.</p></div></div><div className="summary-metric"><span>FINDINGS</span><strong>{findings.length.toString().padStart(2, '0')}</strong></div><div className="summary-metric"><span>THEMES</span><strong>{themeCounts.filter((item) => item.count).length.toString().padStart(2, '0')}</strong></div></div>
      <div className="overview-grid"><ThemeChart themeCounts={themeCounts} /><section className="panel findings-panel"><div className="panel-heading"><div><div className="panel-kicker">EXPLORE THIS REVIEW</div><h2>Findings</h2></div><span className="result-count">{filteredFindings.length} entries</span></div><div className="filter-row" aria-label="Filter findings by theme">{['all', 'sleep', 'work', 'relationships'].map((item) => <button key={item} onClick={() => setFilter(item)} className={filter === item ? 'filter-chip selected' : 'filter-chip'}>{item === 'all' ? 'All themes' : item}</button>)}</div><div className="findings-columns"><span>THEME / EXCERPT</span><span>SENTIMENT</span><span>DATE</span></div><FindingsList findings={filteredFindings} allFindings={findings} selectedId={selectedId} onSelect={setSelectedId} /></section></div>
      {selected && <FindingDetail finding={selected} />}
    </> : <section className="panel no-review-panel"><div className="empty-symbol">✳</div><h2>This patient doesn’t have a saved review yet.</h2><p>When analysis is connected, each completed conversation review will be saved here so you can return to it for a later meeting.</p><button className="secondary-button" onClick={onNewReview}>Prepare a conversation</button><div className="demo-explain">Selecting a conversation will not run ML analysis in this prototype.</div></section>}
    <footer className="page-foot"><span>MindTrace</span><span>Supplementary reference only · Not a diagnostic tool</span><span>Local browser demo · No ML analysis connected</span></footer>
  </section>
}
