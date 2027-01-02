import findingsJson from '../../../sample-data/findings.json'
import messagesJson from '../../../sample-data/messages.json'

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

async function request(path, { token, headers = {}, ...options } = {}) {
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...headers,
      },
    })
  } catch {
    throw new Error('Could not reach the MindTrace API. Start FastAPI and check VITE_DEV_API_TARGET.')
  }
  const contentType = response.headers.get('content-type') || ''
  const body = contentType.includes('application/json')
    ? await response.json().catch(() => ({}))
    : {}
  if (!response.ok) {
    if (response.status >= 500 && !body.detail && !body.message) {
      throw new Error('The MindTrace API could not be reached. Start FastAPI on port 8000, then try again.')
    }
    const error = new Error(body.detail || body.message || `Request failed (${response.status})`)
    error.status = response.status
    throw error
  }
  return body
}

export async function authenticate(email, password, register = false) {
  const body = await request(register ? '/auth/register' : '/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  return body.access_token
}

export async function listPatients(token) {
  const body = await request('/patients', { token })
  return body.patients || []
}

export async function createPatient(token, alias) {
  return request('/patients', { token, method: 'POST', body: JSON.stringify({ alias }) })
}

export async function uploadConversation(token, { patientId, platform, file }) {
  const form = new FormData()
  form.set('patient_id', String(patientId))
  form.set('platform', platform)
  form.set('file', file)
  return request('/uploads', { token, method: 'POST', body: form })
}

export async function startJob(token, uploadId) {
  return request(`/jobs/${uploadId}`, { token, method: 'POST' })
}

export async function getJob(token, jobId) {
  return request(`/jobs/${jobId}`, { token })
}

function formatPeriod(periodType, value) {
  const date = new Date(`${String(value).slice(0, 10)}T00:00:00Z`)
  return `${periodType} starting ${new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }).format(date)}`
}

export async function loadPatientReviews(token, patientId) {
  const result = await request(`/insights/patients/${patientId}`, { token })
  const insights = result.insights || []
  const reviews = await Promise.all(insights.map(async (insight) => {
    const evidenceResult = await request(`/insights/${insight.id}/evidence`, { token })
    const evidence = evidenceResult.evidence || []
    const findings = evidence.length ? evidence.map((item) => ({
      id: `evidence-${item.id}`,
      insightId: insight.id,
      theme: insight.category,
      sentiment: item.sentiment || insight.sentiment || null,
      message_id: item.message_id || null,
      timestamp: item.sent_at || insight.period_start,
      excerpt: item.quote,
      summary: insight.summary,
      sourceMessage: item.message_text ? { text: item.message_text } : null,
      sourceUnavailable: !item.message_text,
      evidence,
    })) : [{
      id: `insight-${insight.id}`,
      insightId: insight.id,
      theme: insight.category,
      sentiment: insight.sentiment || null,
      message_id: null,
      timestamp: insight.period_start,
      excerpt: insight.summary,
      summary: insight.summary,
      sourceMessage: null,
      sourceUnavailable: true,
      evidence: [],
    }]
    const themeCounts = [...new Set(findings.map((finding) => finding.theme))].map((theme) => ({
      theme,
      count: findings.filter((finding) => finding.theme === theme).length,
    }))
    const lifeEvents = result.life_events || (/life.?event/i.test(insight.category)
      ? evidence.map((item) => ({ id: item.id, timestamp: item.sent_at || insight.period_start, title: insight.summary, excerpt: item.quote, message_id: item.message_id }))
      : [])
    return {
      id: `insight-${insight.id}`,
      title: `${insight.category} · ${formatPeriod(insight.period_type, insight.period_start)}`,
      createdAt: insight.created_at || insight.period_start,
      summary: insight.summary,
      findings,
      themeCounts,
      messages: result.messages || [],
      lifeEvents,
      sentimentTrend: result.sentiment_trend || null,
      stressRate: result.stress_rate || null,
      sample: false,
      source: 'api',
      periodType: insight.period_type,
      periodStart: insight.period_start,
      model: insight.model,
    }
  }))
  return reviews.sort((a, b) => String(b.createdAt).localeCompare(String(a.createdAt)))
}

// Keep sample loading and source linking here so this module can later be replaced by API calls.
export async function loadSampleData() {
  const messagesById = new Map(messagesJson.map((message) => [message.message_id, message]))
  const findings = findingsJson.map((finding) => ({
    ...finding,
    sourceMessage: messagesById.get(finding.message_id),
  }))

  if (findings.some((finding) => !finding.sourceMessage)) {
    throw new Error('A finding could not be linked to its source message.')
  }

  const themeCounts = ['sleep', 'work', 'relationships'].map((theme) => ({
    theme,
    count: findings.filter((finding) => finding.theme === theme).length,
  }))
  let openRouterDemoJson = null
  try {
    const response = await fetch('/openrouter-demo.json')
    if (response.ok) openRouterDemoJson = await response.json()
  } catch {
    // OpenRouter demo output is optional until the demo succeeds once.
  }
  if (!openRouterDemoJson) return { findings, themeCounts, messages: messagesJson }

  const demoMessagesById = new Map(openRouterDemoJson.messages.map((message) => [message.message_id, message]))
  const demoFindings = openRouterDemoJson.insights.flatMap((insight, insightIndex) =>
    insight.evidence.map((evidence, evidenceIndex) => {
      const sourceMessage = demoMessagesById.get(evidence.message_id)
      if (!sourceMessage) throw new Error('An OpenRouter demo quote could not be linked to its source message.')
      return {
        id: `openrouter-${insightIndex}-${evidenceIndex}`,
        theme: insight.category,
        summary: insight.summary,
        excerpt: evidence.quote,
        message_id: evidence.message_id,
        timestamp: sourceMessage.timestamp || openRouterDemoJson.generated_at,
        sourceMessage,
      }
    }),
  )
  const demoThemeCounts = [...new Set(demoFindings.map((finding) => finding.theme))].map((theme) => ({
    theme,
    count: demoFindings.filter((finding) => finding.theme === theme).length,
  }))
  const openRouterReview = {
    id: 'openrouter-demo-review',
    title: 'OpenRouter analysis · demo data',
    createdAt: openRouterDemoJson.generated_at,
    summary: 'Validated theme summaries and source quotes from the OpenRouter demo.',
    findings: demoFindings,
    themeCounts: demoThemeCounts,
    messages: openRouterDemoJson.messages,
    lifeEvents: [],
    sample: true,
    demoLabel: openRouterDemoJson.label,
  }
  return { findings, themeCounts, messages: messagesJson, openRouterReview }
}
