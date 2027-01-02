import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, Navigate, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { motion } from 'motion/react'
import {
  ArrowLeft, ArrowRight, AudioLines, CalendarDays, Check, ChevronRight, Clock3, FileAudio2,
  FileText, HeartPulse, MessageCircle, Sparkles, Upload,
  UserRound, UsersRound,
} from 'lucide-react'
import {
  Bar, BarChart, CartesianGrid, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'
import { entityConfig, conversations, evidence, insights, jobs, messages, patients, prompts, uploads } from '../data/mockData'
import { createEntityRecord, getConversationMessages, getEntity, getEntityRecord, updateEntityRecord, uploadDocument } from '../services/api'
import { Avatar, Button, EmptyState, Icon, Modal, PageHeading, ProgressBar, SearchField, StatusBadge } from '../components/ui'

const recordsByEntity = { patients, uploads, jobs, conversations, insights, evidence, prompts }
const field = (label) => label.toLowerCase().replaceAll(' ', '-')

function readLocalRecords(entity) {
  if (import.meta.env.VITE_API_BASE_URL) return []
  try {
    const records = JSON.parse(localStorage.getItem(`mindtrace-${entity}`) || '[]')
    return Array.isArray(records) ? records : []
  } catch {
    return []
  }
}

function persistLocalRecords(entity, records) {
  if (import.meta.env.VITE_API_BASE_URL) return
  localStorage.setItem(`mindtrace-${entity}`, JSON.stringify(records))
}

function unwrapList(response) {
  const records = Array.isArray(response) ? response : response?.items
  if (!Array.isArray(records)) throw new Error('The API response must be an array or an object with an items array.')
  return records
}

function unwrapRecord(response) {
  const record = response?.item || response
  if (!record || typeof record !== 'object' || Array.isArray(record)) {
    throw new Error('The API response must contain a record object.')
  }
  return record
}

function recordName(entity, record) {
  if (entity === 'patients') return record.name
  if (entity === 'uploads') return record.name
  if (entity === 'jobs') return record.name
  if (entity === 'conversations') return record.name
  if (entity === 'insights') return record.title
  if (entity === 'evidence') return record.quote
  if (entity === 'prompts') return record.name
  return 'Record'
}

function StatusCell({ value }) {
  return <StatusBadge status={value} />
}

function PatientDialog({ onClose, onSaved, initialPatient }) {
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const values = Object.fromEntries(new FormData(event.currentTarget))
    if (!values.name?.trim() || !/^\S+@\S+\.\S+$/.test(values.email || '')) {
      setError('Add a patient name and a valid email address.')
      return
    }
    const patient = {
      ...initialPatient,
      id: initialPatient?.id || `PT-${Date.now().toString().slice(-4)}`,
      name: values.name.trim(),
      initials: values.name.trim().split(/\s+/).map((part) => part[0]).join('').slice(0, 2).toUpperCase(),
      color: 'violet',
      email: values.email.trim(),
      last: initialPatient?.last || 'Just added',
      conversations: initialPatient?.conversations || 0,
      status: initialPatient?.status || 'Active',
      age: Number(values.age) || '—',
      since: initialPatient?.since || new Date().toLocaleDateString('en-US', { month: 'short', day: '2-digit', year: 'numeric' }),
      condition: values.condition || 'Not specified',
      note: values.note || 'No clinical notes added yet.',
    }
    setSaving(true)
    try {
      let savedPatient = patient
      if (import.meta.env.VITE_API_BASE_URL) {
        const response = initialPatient
          ? await updateEntityRecord('patients', patient.id, patient)
          : await createEntityRecord('patients', patient)
        savedPatient = unwrapRecord(response)
      }
      const nextRecords = [savedPatient, ...readLocalRecords('patients').filter((item) => item.id !== savedPatient.id)]
      persistLocalRecords('patients', nextRecords)
      onSaved(savedPatient)
      onClose()
    } catch {
      setError('We couldn’t save this patient. Please try again.')
      setSaving(false)
    }
  }

  return <Modal title={initialPatient ? 'Edit patient' : 'Add a patient'} description={initialPatient ? 'Update this patient record.' : 'Create a patient record in the demo workspace.'} onClose={onClose}>
    <form className="modal-form" onSubmit={submit}>
      <div className="form-grid-two">
        <label className="form-field"><span>Full name <i>*</i></span><input name="name" defaultValue={initialPatient?.name} placeholder="e.g. Jamie Parker" required autoFocus /></label>
        <label className="form-field"><span>Email address <i>*</i></span><input name="email" type="email" defaultValue={initialPatient?.email} placeholder="patient@email.com" required /></label>
        <label className="form-field"><span>Age</span><input name="age" type="number" min="1" max="120" defaultValue={initialPatient?.age === '—' ? '' : initialPatient?.age} placeholder="—" /></label>
        <label className="form-field"><span>Care focus</span><input name="condition" defaultValue={initialPatient?.condition} placeholder="e.g. Anxiety" /></label>
      </div>
      <label className="form-field"><span>Clinical note</span><textarea name="note" rows="3" defaultValue={initialPatient?.note} placeholder="Add a brief note for your care team..." /></label>
      {error && <div className="form-error" role="alert">{error}</div>}
      <div className="modal-actions"><Button variant="secondary" type="button" onClick={onClose}>Cancel</Button><Button type="submit" disabled={saving}>{saving ? 'Saving…' : initialPatient ? 'Save changes' : 'Add patient'}</Button></div>
    </form>
  </Modal>
}

function UploadDialog({ onClose, onUploaded }) {
  const inputRef = useRef(null)
  const [file, setFile] = useState(null)
  const [patientId, setPatientId] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const apiEnabled = Boolean(import.meta.env.VITE_API_BASE_URL)
  const [patientResult, setPatientResult] = useState({ records: null, error: '' })
  const patientOptions = apiEnabled ? patientResult.records || [] : patients.filter((item) => item.status === 'Active')
  const loadingPatients = apiEnabled && patientResult.records === null && !patientResult.error
  useEffect(() => {
    if (!apiEnabled) return undefined
    let current = true
    getEntity('patients')
      .then((response) => {
        if (current) setPatientResult({ records: unwrapList(response), error: '' })
      })
      .catch(() => {
        if (current) setPatientResult({ records: null, error: 'Could not load patients for this upload.' })
      })
    return () => { current = false }
  }, [apiEnabled])

  function chooseFile(candidate) {
    if (!candidate) return
    if (!/\.zip$/i.test(candidate.name)) {
      setError('Choose a ZIP (.zip) file.')
      setFile(null)
      if (inputRef.current) inputRef.current.value = ''
      return
    }
    if (candidate.size > 50 * 1024 * 1024) {
      setError('Files must be 50 MB or smaller.')
      setFile(null)
      return
    }
    setError('')
    setFile(candidate)
  }

  async function submit(event) {
    event.preventDefault()
    if (!file) {
      setError('Choose a file to upload.')
      return
    }
    if (!/\.zip$/i.test(file.name)) {
      setError('Choose a ZIP (.zip) file.')
      return
    }
    setSaving(true)
    try {
      const response = apiEnabled ? await uploadDocument(file, patientId) : null
      const patient = patientOptions.find((item) => item.id === patientId)
      let uploaded = {
        id: `UP-${Date.now().toString().slice(-4)}`,
        name: file.name,
        patient: patient?.name || 'Unassigned',
        patientId,
        uploaded: 'Just now',
        size: file.size > 1024 * 1024 ? `${(file.size / (1024 * 1024)).toFixed(1)} MB` : `${Math.max(1, Math.round(file.size / 1024))} KB`,
        type: file.type.includes('audio') ? 'Audio recording' : file.name.split('.').pop()?.toUpperCase() || 'Document',
        status: 'Processing',
        progress: 8,
      }
      if (response) uploaded = unwrapRecord(response)
      const nextRecords = [uploaded, ...readLocalRecords('uploads')]
      persistLocalRecords('uploads', nextRecords)
      onUploaded(uploaded)
      onClose()
    } catch {
      setError('The upload could not be completed. Check your connection and try again.')
      setSaving(false)
    }
  }

  return <Modal title="Upload a patient record" description="Upload a ZIP archive containing patient records for analysis." onClose={onClose}>
    <form className="modal-form" onSubmit={submit}>
      <button className={`drop-zone ${file ? 'drop-zone-selected' : ''}`} type="button" onClick={() => inputRef.current?.click()} onDragOver={(event) => event.preventDefault()} onDrop={(event) => { event.preventDefault(); chooseFile(event.dataTransfer.files[0]) }}>
        <span className="drop-zone-icon">{file ? <FileText size={20} /> : <Upload size={20} />}</span>
        <strong>{file ? file.name : 'Click to browse or drag a ZIP file here'}</strong>
        <small>{file ? `${(file.size / 1024 / 1024).toFixed(1)} MB · Ready to upload` : 'ZIP archive (.zip) · Max 50 MB'}</small>
      </button>
      <input ref={inputRef} type="file" hidden accept=".zip,application/zip,application/x-zip-compressed" onChange={(event) => chooseFile(event.target.files?.[0])} />
      <label className="form-field"><span>Patient <i>*</i></span><select value={patientId} onChange={(event) => setPatientId(event.target.value)} required disabled={loadingPatients || Boolean(patientResult.error)}><option value="">{loadingPatients ? 'Loading patients…' : 'Select a patient'}</option>{patientOptions.filter((item) => item.status !== 'Archived').map((item) => <option key={item.id} value={item.id}>{item.name} · {item.id}</option>)}</select></label>
      {patientResult.error && <div className="form-error" role="alert">{patientResult.error}</div>}
      {error && <div className="form-error" role="alert">{error}</div>}
      <div className="modal-actions"><Button variant="secondary" type="button" onClick={onClose}>Cancel</Button><Button type="submit" disabled={saving}>{saving ? 'Uploading…' : 'Start upload'}</Button></div>
    </form>
  </Modal>
}

function CellContent({ entity, record }) {
  switch (entity) {
    case 'patients':
      return <><Avatar initials={record.initials} color={record.color} size="sm" /><span className="table-primary"><strong>{record.name}</strong><small>{record.id}</small></span></>
    case 'uploads':
      return <><span className={`file-icon ${record.type.toLowerCase().includes('audio') ? 'file-audio' : ''}`}>{record.type.toLowerCase().includes('audio') ? <FileAudio2 size={17} /> : <FileText size={17} />}</span><span className="table-primary"><strong className="truncate">{record.name}</strong><small>{record.size} · {record.type}</small></span></>
    case 'jobs':
      return <><span className="job-icon"><Sparkles size={16} /></span><span className="table-primary"><strong>{record.name}</strong><small>{record.id}</small></span></>
    case 'conversations': {
      const person = patients.find((item) => item.id === record.patientId)
      return <><Avatar initials={person?.initials} color={person?.color} size="sm" /><span className="table-primary"><strong>{record.name}</strong><small>{record.id}</small></span></>
    }
    case 'insights':
      return <><span className="insight-icon"><Sparkles size={15} /></span><span className="table-primary"><strong>{record.title}</strong><small>{record.id}</small></span></>
    case 'evidence':
      return <span className="evidence-quote">“{record.quote}”</span>
    case 'prompts':
      return <><span className="prompt-version">{record.version}</span><span className="table-primary"><strong>{record.name}</strong><small>{record.id}</small></span></>
    default:
      return recordName(entity, record)
  }
}

function dataForCell(entity, record, heading) {
  const key = field(heading)
  if (entity === 'patients') return { patient: null, 'patient-id': record.id, email: record.email, 'last-activity': record.last, conversations: record.conversations, status: record.status }[key]
  if (entity === 'uploads') return { file: null, patient: record.patient, uploaded: record.uploaded, size: record.size, type: record.type, status: record.status }[key]
  if (entity === 'jobs') return { job: null, patient: record.patient, upload: record.upload, started: record.started, duration: record.duration, status: record.status }[key]
  if (entity === 'conversations') return { conversation: null, patient: record.patient, date: record.date, duration: record.duration, messages: record.messages, status: record.status }[key]
  if (entity === 'insights') return { insight: null, patient: record.patient, conversation: record.conversation, category: record.category, confidence: record.confidence, reviewed: record.reviewed }[key]
  if (entity === 'evidence') return { evidence: null, patient: record.patient, conversation: record.conversation, 'linked-insight': record.insight, captured: record.captured, source: record.source }[key]
  return { version: null, name: null, created: record.created, 'used-by': `${record.used} analyses`, owner: record.owner, status: record.status }[key]
}

function getRecordLink(entity, record) {
  return `/${entity}/${record.id}`
}

function statusMatches(record, filter) {
  if (filter.startsWith('All')) return true
  const target = filter.toLowerCase()
  const status = String(record.status || '').toLowerCase()
  if (target === 'active') return status === 'active'
  if (target === 'archived') return status === 'archived'
  if (target === 'analyzed') return status === 'analyzed'
  if (target === 'in review') return status.includes('review')
  if (target === 'unreviewed') return status.includes('needs review')
  if (target === 'reviewed') return status === 'reviewed'
  if (target === 'patient message' || target === 'clinical note') return record.source?.toLowerCase().includes(target) || record.type?.toLowerCase().includes(target)
  return status.includes(target)
}

export function EntityList() {
  const { entity } = useParams()
  const [params, setParams] = useSearchParams()
  const config = entityConfig[entity]
  const query = params.get('search') || ''
  const [activeFilter, setActiveFilter] = useState(config?.filters[0] || '')
  const [showPatientDialog, setShowPatientDialog] = useState(false)
  const [showUploadDialog, setShowUploadDialog] = useState(false)
  const [localPatients, setLocalPatients] = useState(() => readLocalRecords('patients'))
  const [localUploads, setLocalUploads] = useState(() => readLocalRecords('uploads'))
  const apiEnabled = Boolean(import.meta.env.VITE_API_BASE_URL)
  const [reloadKey, setReloadKey] = useState(0)
  const requestKey = `${entity}:${reloadKey}`
  const [listResult, setListResult] = useState({ key: '', records: null, error: '' })
  const apiLoading = apiEnabled && listResult.key !== requestKey
  const apiError = apiEnabled && listResult.key === requestKey ? listResult.error : ''
  const remoteRecords = apiEnabled && listResult.key === requestKey ? listResult.records : null
  const navigate = useNavigate()
  useEffect(() => {
    if (!apiEnabled) return undefined
    let current = true
    getEntity(entity)
      .then((response) => {
        if (current) setListResult({ key: requestKey, records: unwrapList(response), error: '' })
      })
      .catch(() => {
        if (current) setListResult({ key: requestKey, records: null, error: `Could not load ${config?.title.toLowerCase() || 'records'}. Check the backend connection and try again.` })
      })
    return () => { current = false }
  }, [apiEnabled, entity, requestKey, config])
  const records = useMemo(
    () => apiEnabled
      ? [...(entity === 'patients' ? localPatients : entity === 'uploads' ? localUploads : []), ...(remoteRecords || [])]
      : entity === 'patients' ? [...localPatients, ...patients] : entity === 'uploads' ? [...localUploads, ...uploads] : recordsByEntity[entity] || [],
    [apiEnabled, entity, localPatients, localUploads, remoteRecords],
  )
  const selectedFilter = config?.filters.includes(activeFilter) ? activeFilter : config?.filters[0] || ''
  const filteredRecords = useMemo(() => records.filter((record) => {
    const searchable = Object.values(record).join(' ').toLowerCase()
    return searchable.includes(query.toLowerCase()) && statusMatches(record, selectedFilter)
  }), [records, query, selectedFilter])
  if (!config) return <Navigate to="/patients" replace />
  const hasAction = entity === 'patients' || entity === 'uploads'
  const actionTitle = entity === 'patients' ? 'Add patient' : entity === 'uploads' ? 'Upload records' : null

  function setSearch(value) {
    const nextParams = new URLSearchParams(params)
    if (value) nextParams.set('search', value)
    else nextParams.delete('search')
    setParams(nextParams, { replace: true })
  }

  return (
    <motion.div className="entity-page" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.22 }}>
      <PageHeading eyebrow="CLINICAL WORKSPACE" title={config.title} description={config.description} actions={hasAction && <Button icon={entity === 'patients' ? 'Plus' : 'Upload'} onClick={() => entity === 'patients' ? setShowPatientDialog(true) : setShowUploadDialog(true)}>{actionTitle}</Button>} />
      <div className="entity-summary-row"><div className="entity-count"><strong>{filteredRecords.length}</strong> {entity === 'patients' ? 'patients' : config.title.toLowerCase()}<span className="summary-separator">·</span><span>{entity === 'patients' ? '8 added this month' : entity === 'uploads' ? '12 uploaded this week' : 'Updated just now'}</span></div><span className="privacy-note"><Icon name="ShieldCheck" size={14} /> Sample data · demo mode</span></div>
      <section className="surface table-surface">
        <div className="table-toolbar">
          <div className="filter-tabs">{config.filters.map((filter) => <button key={filter} className={`filter-tab ${selectedFilter === filter ? 'selected' : ''}`} onClick={() => setActiveFilter(filter)}>{filter}{filter === 'Processing' && <span className="filter-tab-count">1</span>}</button>)}</div>
          <div className="table-tools"><SearchField value={query} onChange={setSearch} placeholder={`Search ${config.title.toLowerCase()}...`} /></div>
        </div>
        {apiLoading ? <div className="inline-loading"><span className="loading-spinner" />Loading {config.title.toLowerCase()}…</div> : apiError ? <EmptyState title="Couldn’t load records" description={apiError} action={<Button variant="secondary" onClick={() => setReloadKey((value) => value + 1)}>Try again</Button>} /> : filteredRecords.length ? <div className="table-scroll"><table className={`data-table table-${entity}`}><thead><tr>{config.fields.map((heading) => <th key={heading}>{heading}</th>)}<th aria-label="Actions" /></tr></thead><tbody>
          {filteredRecords.map((record) => <tr key={record.id} onClick={() => navigate(getRecordLink(entity, record))} className="clickable-row">
            {config.fields.map((heading, index) => <td key={heading} className={index === 0 ? 'first-column' : ''}>
              {index === 0 ? <Link className="table-first-link" to={getRecordLink(entity, record)} onClick={(event) => event.stopPropagation()}><CellContent entity={entity} record={record} /></Link> :
                heading === 'Status' || heading === 'Reviewed' ? <StatusCell value={dataForCell(entity, record, heading)} /> :
                  entity === 'jobs' && heading === 'Duration' && record.status === 'Processing' ? <div className="job-progress"><ProgressBar value={record.progress} /><span>{record.progress}%</span></div> :
                    heading === 'Patient' ? <Link className="patient-cell-link" to={`/patients/${record.patientId}`} onClick={(event) => event.stopPropagation()}>{dataForCell(entity, record, heading)}</Link> :
                      <span className={heading === 'Confidence' ? 'confidence-value' : ''}>{dataForCell(entity, record, heading) ?? '—'}</span>}
            </td>)}
            <td><Link className="row-open" to={getRecordLink(entity, record)} onClick={(event) => event.stopPropagation()} aria-label={`Open ${recordName(entity, record)}`}><ChevronRight size={17} /></Link></td>
          </tr>)}
        </tbody></table></div> : <EmptyState title={query ? 'No matching records' : 'Nothing here yet'} description={query ? 'Try a different search or clear your filters.' : `New ${config.singular} records will appear here.`} action={query && <Button variant="secondary" onClick={() => setSearch('')}>Clear search</Button>} />}
        <div className="table-pagination"><span>Showing <strong>{filteredRecords.length ? 1 : 0}–{filteredRecords.length}</strong> of <strong>{records.length}</strong> records</span><div><button disabled aria-label="Previous page"><Icon name="ChevronLeft" size={16} /></button><button className="page-number">1</button><button disabled aria-label="Next page"><Icon name="ChevronRight" size={16} /></button></div></div>
      </section>
      {showPatientDialog && <PatientDialog onClose={() => setShowPatientDialog(false)} onSaved={(patient) => setLocalPatients((current) => [patient, ...current.filter((item) => item.id !== patient.id)])} />}
      {showUploadDialog && <UploadDialog onClose={() => setShowUploadDialog(false)} onUploaded={(upload) => setLocalUploads((current) => [upload, ...current])} />}
    </motion.div>
  )
}

function DetailHeader({ entity, record }) {
  const config = entityConfig[entity]
  return <div className="detail-back"><Link to={`/${entity}`}><ArrowLeft size={15} /> Back to {config.title.toLowerCase()}</Link><span className="detail-record-id">{record.id}</span></div>
}

function InsightMini({ record }) {
  return <div className="insight-detail-card">
    <div className="detail-card-label"><span className="insight-icon"><Sparkles size={15} /></span> AI-generated insight <StatusBadge status={record.reviewed} /></div>
    <h3>{record.title}</h3><p>{record.description}</p>
    <div className="insight-confidence"><span>Model confidence</span><strong>{record.confidence}</strong><ProgressBar value={Number.parseInt(record.confidence, 10)} /></div>
    <Link to={`/conversations/${record.conversation}`} className="text-link">View source conversation <ArrowRight size={14} /></Link>
  </div>
}

export function EntityDetail() {
  const { entity, recordId } = useParams()
  const config = entityConfig[entity]
  const [showEditPatient, setShowEditPatient] = useState(false)
  const [editedPatient, setEditedPatient] = useState(null)
  const apiEnabled = Boolean(import.meta.env.VITE_API_BASE_URL)
  const [reloadKey, setReloadKey] = useState(0)
  const requestKey = `${entity}:${recordId}:${reloadKey}`
  const [detailResult, setDetailResult] = useState({ key: '', record: null, error: '' })
  const apiLoading = apiEnabled && detailResult.key !== requestKey
  const apiError = apiEnabled && detailResult.key === requestKey ? detailResult.error : ''
  const remoteRecord = apiEnabled && detailResult.key === requestKey ? detailResult.record : null
  useEffect(() => {
    if (!apiEnabled || !config) return undefined
    let current = true
    getEntityRecord(entity, recordId)
      .then((response) => {
        if (current) setDetailResult({ key: requestKey, record: unwrapRecord(response), error: '' })
      })
      .catch(() => {
        if (current) setDetailResult({ key: requestKey, record: null, error: 'Could not load this record. Check the backend connection and try again.' })
      })
    return () => { current = false }
  }, [apiEnabled, config, entity, recordId, requestKey])
  if (!config) return <Navigate to="/patients" replace />
  const record = apiEnabled
    ? remoteRecord
    : editedPatient?.id === recordId ? editedPatient : [...readLocalRecords(entity), ...(recordsByEntity[entity] || [])].find((item) => item.id === recordId)
  if (apiLoading) return <div className="inline-loading"><span className="loading-spinner" />Loading record…</div>
  if (apiError) return <div className="detail-page"><DetailHeader entity={entity} record={{ id: recordId }} /><EmptyState title="Couldn’t load record" description={apiError} action={<Button variant="secondary" onClick={() => setReloadKey((value) => value + 1)}>Try again</Button>} /></div>
  if (!record) return <div className="detail-page"><Link className="detail-back-link" to={`/${entity}`}><ArrowLeft size={15} /> Back to {config.title}</Link><EmptyState title="Record not found" description="This record may have been removed or is not available in the demo dataset." /></div>
  const linkedPatientId = record.patientId
  const patient = entity === 'patients' ? record : typeof record.patient === 'object' ? record.patient : patients.find((item) => item.id === linkedPatientId)
  const title = recordName(entity, record)

  return <motion.div className="detail-page" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
    <DetailHeader entity={entity} record={record} />
    <PageHeading eyebrow={config.title.toUpperCase()} title={title} description={entity === 'patients' ? `Patient ID ${record.id} · Patient since ${record.since}` : record.patient ? `Patient · ${record.patient} · ${record.id}` : `Record ${record.id}`} actions={entity === 'patients' ? <><StatusBadge status={record.status || 'Active'} /><Button variant="secondary" icon="UserRound" onClick={() => setShowEditPatient(true)}>Edit patient</Button></> : <StatusBadge status={record.status || record.reviewed || 'Active'} />} />
    <div className="detail-layout">
      <div className="detail-main-column">
        {entity === 'patients' && <section className="surface detail-panel patient-overview">
          <div className="detail-panel-title"><span>Patient overview</span><button className="subtle-button"><Icon name="MoreHorizontal" /></button></div>
          <div className="patient-profile-large"><Avatar initials={record.initials} color={record.color} size="lg" /><div><h2>{record.name}</h2><span>{record.email}</span></div></div>
          <div className="detail-facts"><div><span>Patient ID</span><strong>{record.id}</strong></div><div><span>Age</span><strong>{record.age} years</strong></div><div><span>Care focus</span><strong>{record.condition}</strong></div><div><span>Last activity</span><strong>{record.last}</strong></div></div>
          <div className="clinical-note"><div className="detail-card-label"><FileText size={15} /> Clinical note</div><p>{record.note}</p></div>
        </section>}
        {entity === 'conversations' && <section className="surface detail-panel">
          <div className="detail-panel-title"><span>Conversation summary</span><Link className="text-link" to={`/conversations/${record.id}/messages`}>Open transcript <ArrowRight size={13} /></Link></div>
          <p className="detail-paragraph">{record.summary}</p>
          <div className="conversation-stats"><div><span><Clock3 size={15} /> Duration</span><strong>{record.duration}</strong></div><div><span><MessageCircle size={15} /> Messages</span><strong>{record.messages}</strong></div><div><span><HeartPulse size={15} /> Sentiment</span><strong>{record.sentiment}/100</strong></div></div>
          <div className="transcript-preview"><div className="detail-card-label">Recent messages <Link to={`/conversations/${record.id}/messages`}>View all</Link></div>{messages.slice(0, 3).map((message) => <div className="preview-message" key={message.id}><Avatar initials={message.initials} color={message.sender === 'Therapist' ? 'purple' : 'rose'} size="xs" /><span><strong>{message.sender}</strong><small>{message.text}</small></span><time>{message.time}</time></div>)}</div>
        </section>}
        {entity === 'insights' && <section className="surface detail-panel"><InsightMini record={record} /><div className="evidence-section-title">Supporting evidence <Link to="/evidence">View library <ArrowRight size={13} /></Link></div>{evidence.filter((item) => item.patientId === record.patientId).slice(0, 2).map((item) => <Link className="evidence-detail-row" to={`/evidence/${item.id}`} key={item.id}><span className="quote-mark-small">“</span><span><strong>{item.quote}</strong><small>{item.captured}</small></span><ChevronRight size={16} /></Link>)}</section>}
        {entity === 'evidence' && <section className="surface detail-panel evidence-detail-panel"><div className="detail-card-label"><span className="evidence-source-mark"><MessageCircle size={15} /></span> Supporting evidence</div><blockquote>“{record.quote}”</blockquote><div className="detail-facts"><div><span>Source</span><strong>{record.source}</strong></div><div><span>Captured</span><strong>{record.captured}</strong></div></div><div className="linked-insight"><span className="insight-icon"><Sparkles size={15} /></span><span><small>Linked AI insight</small><strong>{record.insight}</strong></span><Link to={`/insights/${insights.find((item) => item.title === record.insight)?.id}`}><ArrowRight size={15} /></Link></div></section>}
        {entity === 'jobs' && <section className="surface detail-panel"><div className="detail-panel-title"><span>Job progress</span><StatusBadge status={record.status} /></div><div className="large-progress"><div><strong>{record.progress}%</strong><span>{record.status === 'Completed' ? 'Analysis completed' : record.status === 'Failed' ? 'Needs attention' : 'Processing your upload'}</span></div><ProgressBar value={record.progress} tone={record.status === 'Failed' ? 'coral' : 'purple'} /></div><p className="detail-paragraph">{record.detail}</p><div className="job-steps">{['Upload received', 'Transcription', 'Insight analysis', 'Ready for review'].map((step, index) => <div key={step} className={`job-step ${index < (record.status === 'Completed' ? 4 : Math.floor(record.progress / 25)) ? 'step-done' : ''}`}><span>{index < (record.status === 'Completed' ? 4 : Math.floor(record.progress / 25)) ? <Check size={12} /> : index + 1}</span><strong>{step}</strong></div>)}</div></section>}
        {entity === 'uploads' && <section className="surface detail-panel"><div className="upload-detail-file"><span className="upload-large-icon">{record.type.toLowerCase().includes('audio') ? <AudioLines size={24} /> : <FileText size={24} />}</span><div><h3>{record.name}</h3><p>{record.type} · {record.size}</p></div><Button variant="secondary" icon="Download">Download</Button></div><div className="detail-facts"><div><span>Uploaded</span><strong>{record.uploaded}</strong></div><div><span>Patient</span><strong><Link to={`/patients/${record.patientId}`}>{record.patient}</Link></strong></div><div><span>Processing status</span><StatusBadge status={record.status} /></div></div><div className="upload-next-step"><Sparkles size={17} /><span><strong>Analysis is linked to a processing job</strong><small>Review the extracted insights once processing is complete.</small></span><Link to={`/jobs/${jobs.find((item) => item.upload === record.name)?.id || jobs[0].id}`}><ArrowRight size={16} /></Link></div></section>}
        {entity === 'prompts' && <section className="surface detail-panel"><div className="prompt-detail-top"><span className="prompt-version prompt-version-large">{record.version}</span><StatusBadge status={record.status} /></div><h2>{record.name}</h2><p className="detail-paragraph">{record.description}</p><div className="detail-facts"><div><span>Created</span><strong>{record.created}</strong></div><div><span>Analyses using this version</span><strong>{record.used}</strong></div><div><span>Owner</span><strong>{record.owner}</strong></div></div><div className="prompt-guidance"><Icon name="ShieldCheck" size={16} /><p>AI-generated outputs are designed to support clinician review and should not replace professional judgment.</p></div></section>}
      </div>
      <aside className="detail-side-column">
        <section className="surface side-panel"><div className="detail-panel-title"><span>Linked patient</span><UserRound size={16} /></div>{patient ? <Link to={`/patients/${patient.id}`} className="linked-patient"><Avatar initials={patient.initials} color={patient.color} /><span><strong>{patient.name}</strong><small>{patient.id}</small></span><ChevronRight size={16} /></Link> : entity === 'patients' ? <><div className="side-patient-big"><Avatar initials={record.initials} color={record.color} size="lg" /><strong>{record.conversations}</strong><span>conversations</span></div><Link className="side-action-link" to={`/conversations?search=${encodeURIComponent(record.name)}`}>View conversations <ArrowRight size={14} /></Link></> : <span className="muted-text">No patient linked</span>}</section>
        <section className="surface side-panel"><div className="detail-panel-title"><span>Related records</span><span className="related-count">{entity === 'patients' ? record.conversations : '3'}</span></div>{entity === 'patients' ? conversations.filter((item) => item.patientId === record.id).map((item) => <Link className="related-row" key={item.id} to={`/conversations/${item.id}`}><span className="related-icon"><MessageCircle size={15} /></span><span><strong>{item.name.split(' · ')[1]}</strong><small>{item.date}</small></span><ChevronRight size={15} /></Link>) : entity === 'conversations' ? <Link className="related-row" to={`/conversations/${record.id}/messages`}><span className="related-icon"><MessageCircle size={15} /></span><span><strong>Message transcript</strong><small>{record.messages} messages</small></span><ChevronRight size={15} /></Link> : <Link className="related-row" to={patient ? `/patients/${patient.id}` : '/conversations'}><span className="related-icon"><UsersRound size={15} /></span><span><strong>{patient ? 'Patient record' : 'Browse conversations'}</strong><small>{patient?.id || 'Related analysis'}</small></span><ChevronRight size={15} /></Link>}</section>
        <div className="privacy-side-note"><Icon name="ShieldCheck" size={16} /><span><strong>Sample data only</strong><small>Connect authentication and access controls before using real patient information.</small></span></div>
      </aside>
    </div>
    {showEditPatient && <PatientDialog initialPatient={record} onClose={() => setShowEditPatient(false)} onSaved={(patientRecord) => setEditedPatient(patientRecord)} />}
  </motion.div>
}

export function MessageViewer() {
  const { recordId } = useParams()
  const apiEnabled = Boolean(import.meta.env.VITE_API_BASE_URL)
  const [reloadKey, setReloadKey] = useState(0)
  const requestKey = `${recordId}:${reloadKey}`
  const [messageResult, setMessageResult] = useState({ key: '', conversation: null, messages: null, error: '' })
  const apiLoading = apiEnabled && messageResult.key !== requestKey
  const apiError = apiEnabled && messageResult.key === requestKey ? messageResult.error : ''
  const remoteConversation = apiEnabled && messageResult.key === requestKey ? messageResult.conversation : null
  const remoteMessages = apiEnabled && messageResult.key === requestKey ? messageResult.messages : null
  const [query, setQuery] = useState('')
  useEffect(() => {
    if (!apiEnabled) return undefined
    let current = true
    Promise.all([getEntityRecord('conversations', recordId), getConversationMessages(recordId)])
      .then(([conversationResponse, messageResponse]) => {
        if (current) setMessageResult({
          key: requestKey,
          conversation: unwrapRecord(conversationResponse),
          messages: unwrapList(messageResponse),
          error: '',
        })
      })
      .catch(() => {
        if (current) setMessageResult({
          key: requestKey,
          conversation: null,
          messages: null,
          error: 'Could not load this conversation. Check the backend connection and try again.',
        })
      })
    return () => { current = false }
  }, [apiEnabled, recordId, requestKey])
  const conversation = apiEnabled ? remoteConversation : conversations.find((item) => item.id === recordId)
  const conversationMessages = apiEnabled ? remoteMessages || [] : messages
  if (apiLoading) return <div className="inline-loading"><span className="loading-spinner" />Loading conversation…</div>
  if (apiError) return <div className="detail-page"><EmptyState title="Couldn’t load conversation" description={apiError} action={<Button variant="secondary" onClick={() => setReloadKey((value) => value + 1)}>Try again</Button>} /></div>
  if (!conversation) return <div className="detail-page"><EmptyState title="Conversation not found" description="This conversation is not available in the demo dataset." action={<Link className="text-link" to="/conversations">Back to conversations <ArrowRight size={14} /></Link>} /></div>
  const patient = patients.find((item) => item.id === conversation.patientId)
  const visibleMessages = conversationMessages.filter((item) => item.text?.toLowerCase().includes(query.toLowerCase()) || item.sender?.toLowerCase().includes(query.toLowerCase()))
  return <div className="detail-page">
    <div className="detail-back"><Link to={`/conversations/${conversation.id}`}><ArrowLeft size={15} /> Back to conversation</Link><span className="detail-record-id">{conversation.id}</span></div>
    <PageHeading eyebrow="MESSAGE VIEWER" title={conversation.name} description={`${conversation.patient} · ${conversation.date} · ${conversation.duration}`} actions={<StatusBadge status={conversation.status} />} />
    <section className="surface message-panel">
      <div className="message-toolbar"><div><span className="online-dot" /><strong>{apiEnabled ? 'Session transcript' : 'Sample transcript'}</strong><small>{apiEnabled ? `${conversationMessages.length} messages` : `${conversationMessages.length} preview messages`}</small></div><SearchField value={query} onChange={setQuery} placeholder="Find in conversation..." /></div>
      <div className="message-list">{visibleMessages.map((message) => {
        const therapist = message.sender === 'Therapist'
        return <div className={`message-row ${therapist ? 'message-therapist' : ''}`} key={message.id}><Avatar initials={message.initials} color={therapist ? 'purple' : patient?.color || 'rose'} size="sm" /><div className="message-body"><div className="message-meta"><strong>{message.sender}</strong><time>{message.time}</time></div><p>{message.text}</p></div></div>
      })}{visibleMessages.length === 0 && <EmptyState title="No messages found" description="Try another word or phrase." />}</div>
      <div className="message-footer"><Icon name="LockKeyhole" size={13} /> Demo transcript — connect authentication before using patient information.</div>
    </section>
    <Link to={`/insights?search=${conversation.patient}`} className="message-insights-cta"><span className="insight-icon"><Sparkles size={17} /></span><span><strong>Explore AI insights from this conversation</strong><small>Review key themes, sentiment, and supporting evidence.</small></span><ArrowRight size={16} /></Link>
  </div>
}

const sentimentData = [
  { day: 'Dec 18', positive: 65, neutral: 24, negative: 11 }, { day: 'Dec 19', positive: 72, neutral: 19, negative: 9 },
  { day: 'Dec 20', positive: 58, neutral: 29, negative: 13 }, { day: 'Dec 21', positive: 69, neutral: 22, negative: 9 },
  { day: 'Dec 22', positive: 76, neutral: 17, negative: 7 }, { day: 'Dec 23', positive: 71, neutral: 21, negative: 8 },
  { day: 'Dec 24', positive: 82, neutral: 13, negative: 5 },
]

export function SentimentPage() {
  return <div className="entity-page sentiment-page">
    <PageHeading eyebrow="CONVERSATION ANALYSIS" title="Sentiment analysis" description="Understand emotional patterns across patient conversations over time." actions={<button className="select-button"><CalendarDays size={15} /> Last 7 days <span>⌄</span></button>} />
    <div className="sentiment-kpi-grid"><div className="surface sentiment-kpi"><span>Average sentiment</span><strong>72.4 <small>/ 100</small></strong><em><Icon name="ArrowUpRight" size={13} /> 8.2% vs. last week</em></div><div className="surface sentiment-kpi"><span>Conversations analyzed</span><strong>42</strong><em className="kpi-neutral">Across 18 patients</em></div><div className="surface sentiment-kpi"><span>Positive trend</span><strong>76%</strong><em><Icon name="ArrowUpRight" size={13} /> 6 sessions improved</em></div><div className="surface sentiment-kpi"><span>Needs attention</span><strong>5</strong><em className="kpi-neutral">Across 4 patients</em></div></div>
    <div className="sentiment-report-grid">
      <section className="surface report-chart-card"><div className="surface-heading"><div><div className="section-title">Sentiment over time</div><p>Daily average across all analyzed sessions</p></div><div className="chart-legend compact-legend"><span><i className="legend-purple" /> Positive</span><span><i className="legend-lilac" /> Neutral</span><span><i className="legend-coral" /> Needs attention</span></div></div>
        <div className="report-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={sentimentData} barGap={3} margin={{ top: 12, right: 5, bottom: 0, left: -20 }}><CartesianGrid vertical={false} stroke="#f0eef5" strokeDasharray="3 5" /><XAxis dataKey="day" axisLine={false} tickLine={false} tick={{ fill: '#9a98ad', fontSize: 13 }} dy={8} /><YAxis axisLine={false} tickLine={false} tick={{ fill: '#aaa8b8', fontSize: 12 }} ticks={[0, 25, 50, 75, 100]} tickFormatter={(value) => `${value}%`} /><Tooltip contentStyle={{ border: '1px solid #eeebf5', borderRadius: 10, fontSize: 14 }} /><Bar dataKey="positive" stackId="a" fill="#7657e8" radius={[3, 3, 0, 0]} /><Bar dataKey="neutral" stackId="a" fill="#d9d2f8" /><Bar dataKey="negative" stackId="a" fill="#f3b7a9" radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div>
      </section>
      <section className="surface patient-sentiment-card"><div className="surface-heading"><div><div className="section-title">Patient sentiment</div><p>Latest analyzed sessions</p></div></div>{conversations.slice(0, 4).map((item) => { const person = patients.find((patient) => patient.id === item.patientId); return <Link key={item.id} className="sentiment-patient-row" to={`/conversations/${item.id}`}><Avatar initials={person?.initials} color={person?.color} size="sm" /><span><strong>{item.patient}</strong><small>{item.name.split(' · ')[1]}</small></span><span className={`sentiment-pill ${item.sentiment < 60 ? 'sentiment-pill-watch' : ''}`}>{item.sentiment}</span></Link> })}</section>
    </div>
    <section className="surface sentiment-list-card"><div className="surface-heading"><div><div className="section-title">Recent conversation scores</div><p>Sentiment is a supportive signal, not a clinical diagnosis.</p></div><Link to="/conversations" className="text-link">All conversations <ArrowRight size={14} /></Link></div><div className="sentiment-conversation-list">{conversations.map((item) => <Link key={item.id} to={`/conversations/${item.id}`} className="sentiment-conversation-row"><span className="sentiment-row-name"><strong>{item.patient}</strong><small>{item.name} · {item.date}</small></span><div className="sentiment-meter"><span style={{ width: `${item.sentiment}%` }} /></div><strong className="score-number">{item.sentiment}</strong><StatusBadge status={item.status} /><ChevronRight size={16} /></Link>)}</div></section>
  </div>
}
