const sentimentClass = (sentiment) => `sentiment sentiment-${sentiment || 'unavailable'}`

function formatDate(timestamp) {
  return new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric' }).format(new Date(timestamp))
}

export default function FindingsList({ findings, selectedId, onSelect }) {
  if (!findings.length) return <div className="empty-findings">No findings for this theme.</div>
  return <div className="findings-list">{findings.map((finding, index) => {
    const key = finding.id || `${finding.message_id || 'finding'}-${index}`
    return <button key={key} className={selectedId === key ? 'finding-row selected' : 'finding-row'} onClick={() => onSelect(key)}><span className={`theme-dot theme-${finding.theme}`} /><span className="finding-copy"><strong>{finding.theme}</strong>{finding.summary && <small>{finding.summary}</small>}<span>“{finding.excerpt}”</span></span><span className={sentimentClass(finding.sentiment)}>{finding.sentiment || 'not supplied'}</span><time>{finding.timestamp ? formatDate(finding.timestamp) : '—'}</time></button>
  })}</div>
}
