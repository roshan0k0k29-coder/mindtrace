const STORAGE_KEY = 'mindtrace.demo.workspaces.v1'
const DEFAULT_EMAIL = 'therapist@mindtrace.demo'

function normalizedEmail(email) {
  return email.trim().toLowerCase()
}

function readAll() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}')
  } catch {
    return {}
  }
}

function writeAll(workspaces) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(workspaces))
}

export function loadWorkspace(email, sampleData) {
  const key = normalizedEmail(email)
  const all = readAll()
  if (all[key]) {
    const workspace = {
      ...all[key],
      patients: (all[key].patients || []).map((patient) => ({
        ...patient,
        reviews: (patient.reviews || []).map((review) => review.sample
          ? { ...review, messages: review.messages || sampleData.messages, lifeEvents: review.lifeEvents || [] }
          : review),
      })),
    }
    if (key === DEFAULT_EMAIL && sampleData.openRouterReview) {
      const demoPatient = workspace.patients.find((patient) => patient.id === 'demo-patient-001')
      if (demoPatient && !demoPatient.reviews.some((review) => review.id === sampleData.openRouterReview.id)) {
        demoPatient.reviews.push(sampleData.openRouterReview)
      }
    }
    all[key] = workspace
    writeAll(all)
    return workspace
  }

  const seeded = key === DEFAULT_EMAIL
    ? [{
        id: 'demo-patient-001',
        label: 'Demo patient 001',
        createdAt: '2026-10-27T00:00:00Z',
        reviews: [{
          id: 'sample-review-001',
          title: 'Sample conversation review',
          createdAt: '2026-11-24T23:05:00Z',
          findings: sampleData.findings,
          themeCounts: sampleData.themeCounts,
          messages: sampleData.messages,
          lifeEvents: [],
          sample: true,
        }, ...(sampleData.openRouterReview ? [sampleData.openRouterReview] : [])],
      }]
    : []
  const workspace = { email: key, patients: seeded }
  all[key] = workspace
  writeAll(all)
  return workspace
}

export function saveWorkspace(workspace) {
  const all = readAll()
  all[normalizedEmail(workspace.email)] = workspace
  writeAll(all)
  return workspace
}

export function makePatient(label) {
  return {
    id: `patient-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    label: label.trim(),
    createdAt: new Date().toISOString(),
    reviews: [],
  }
}

export { DEFAULT_EMAIL }
