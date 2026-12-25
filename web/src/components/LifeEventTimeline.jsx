function eventDate(value) {
  return new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }).format(new Date(value))
}

export default function LifeEventTimeline({ events }) {
  return <section className="panel metric-panel events-panel"><div className="panel-heading"><div><div className="panel-kicker">LIFE EVENTS</div><h2>Timeline</h2></div><span className="sample-tag">SOURCE-LINKED</span></div>{events.length ? <ol className="event-timeline">{events.slice().sort((a, b) => a.timestamp.localeCompare(b.timestamp)).map((event) => <li key={event.id || `${event.timestamp}-${event.message_id}`}><span className="event-dot" /><time>{eventDate(event.timestamp)}</time><strong>{event.title}</strong><p>{event.excerpt}</p>{event.message_id && <small>Source {event.message_id}</small>}</li>)}</ol> : <div className="events-empty"><span>◷</span><strong>No life-event annotations in this data</strong><p>When the analysis response returns dated events with source messages, they’ll appear here.</p></div>}</section>
}
