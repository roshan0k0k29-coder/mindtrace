import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 15000,
})

function entityPath(entity) {
  return entity === 'prompts' ? 'prompt_versions' : entity
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('mindtrace-token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export async function getEntity(entity) {
  const { data } = await api.get(`/${entityPath(entity)}`)
  return data
}

export async function getEntityRecord(entity, id) {
  const { data } = await api.get(`/${entityPath(entity)}/${id}`)
  return data
}

export async function createEntityRecord(entity, record) {
  const { data } = await api.post(`/${entityPath(entity)}`, record)
  return data
}

export async function updateEntityRecord(entity, id, record) {
  const { data } = await api.put(`/${entityPath(entity)}/${id}`, record)
  return data
}

export async function getConversationMessages(conversationId) {
  const { data } = await api.get(`/conversations/${conversationId}/messages`)
  return data
}

export async function uploadDocument(file, patientId) {
  const formData = new FormData()
  formData.append('file', file)
  if (patientId) formData.append('patient_id', patientId)
  const { data } = await api.post('/uploads', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export default api
