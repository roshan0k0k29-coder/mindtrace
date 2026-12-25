function HighlightedText({ text, excerpt }) {
  const start = text.indexOf(excerpt)
  if (start < 0) return text
  return <>{text.slice(0, start)}<mark>{text.slice(start, start + excerpt.length)}</mark>{text.slice(start + excerpt.length)}</>
}

export default function FindingDetail({ finding }) {
  const date = new Intl.DateTimeFormat('en', { month: 'long', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'UTC', timeZoneName: 'short' }).format(new Date(finding.timestamp))
  return <section className="panel detail-panel"><div className="detail-title"><div><div className="panel-kicker">SOURCE CONTEXT</div><h2>Original message</h2></div><span className="source-id">{finding.message_id}</span></div><div className="message-card"><div className="message-meta"><span className="message-avatar">M</span><div><strong>Conversation message</strong><span>{date}</span></div><span className="message-tag">SOURCE</span></div><p className="message-text"><HighlightedText text={finding.sourceMessage.text} excerpt={finding.excerpt} /></p><div className="message-foot"><span>Finding excerpt highlighted</span><span className={`sentiment sentiment-${finding.sentiment}`}>{finding.theme} · {finding.sentiment}</span></div></div><div className="context-note"><span>ⓘ</span> This excerpt is shown in the context of its full source message. Review the original conversation when interpreting themes.</div></section>
}
