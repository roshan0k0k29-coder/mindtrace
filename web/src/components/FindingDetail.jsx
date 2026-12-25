function HighlightedText({ text, excerpt }) {
  const start = text.indexOf(excerpt)
  if (start < 0) return text
  return <>{text.slice(0, start)}<mark>{text.slice(start, start + excerpt.length)}</mark>{text.slice(start + excerpt.length)}</>
}

export default function FindingDetail({ finding }) {
  const date = finding.timestamp ? new Intl.DateTimeFormat('en', { month: 'long', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'UTC', timeZoneName: 'short' }).format(new Date(finding.timestamp)) : 'Date not supplied'
  const sourceText = finding.sourceMessage?.text
  return <section className="panel detail-panel"><div className="detail-title"><div><div className="panel-kicker">SOURCE CONTEXT</div><h2>{sourceText ? 'Original message' : 'Available evidence'}</h2></div><span className="source-id">{finding.message_id || `insight ${finding.insightId || 'details'}`}</span></div><div className="message-card"><div className="message-meta"><span className="message-avatar">M</span><div><strong>{finding.platform || 'Conversation evidence'}</strong><span>{date}</span></div><span className="message-tag">SOURCE</span></div>{finding.summary && <p className="evidence-summary">{finding.summary}</p>}<p className="message-text">{sourceText ? <HighlightedText text={sourceText} excerpt={finding.excerpt} /> : <mark>{finding.excerpt}</mark>}</p><div className="message-foot"><span>{sourceText ? 'Finding excerpt highlighted in the source message' : 'API returned this quote without its full source message'}</span><span className={`sentiment sentiment-${finding.sentiment || 'unavailable'}`}>{finding.theme}{finding.sentiment ? ` · ${finding.sentiment}` : ' · sentiment not supplied'}</span></div></div><div className="context-note"><span>ⓘ</span> {sourceText ? 'This excerpt is shown in the context of its full source message.' : 'The current evidence response does not include the source message ID or full message text, so only the returned quote can be shown.'} Review the original conversation when interpreting themes.</div></section>
}
