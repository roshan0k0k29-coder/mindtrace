export const mockDataNotice = 'Synthetic demo records only. No real patient information or backend data is present.'

export const navGroups = [
  {
    label: 'Workspace',
    items: [
      { label: 'Overview', to: '/dashboard', icon: 'LayoutDashboard' },
      { label: 'Patients', to: '/patients', icon: 'UsersRound', count: '128' },
      { label: 'Uploads', to: '/uploads', icon: 'Files' },
      { label: 'Processing jobs', to: '/jobs', icon: 'Workflow', count: '3', badge: true },
    ],
  },
  {
    label: 'Analysis',
    items: [
      { label: 'Conversations', to: '/conversations', icon: 'MessagesSquare' },
      { label: 'AI insights', to: '/insights', icon: 'Sparkles' },
      { label: 'Sentiment analysis', to: '/sentiment', icon: 'ChartNoAxesCombined' },
      { label: 'Evidence library', to: '/evidence', icon: 'Quote' },
      { label: 'Prompt versions', to: '/prompts', icon: 'Layers3' },
    ],
  },
]

export const entityConfig = {
  patients: {
    title: 'Patients',
    singular: 'patient',
    description: 'Manage patient records and review their conversation history.',
    icon: 'UsersRound',
    fields: ['Patient', 'Patient ID', 'Email', 'Last activity', 'Conversations', 'Status'],
    filters: ['All patients', 'Active', 'Archived'],
  },
  uploads: {
    title: 'Uploads',
    singular: 'upload',
    description: 'Patient documents and conversation recordings in one place.',
    icon: 'Files',
    fields: ['File', 'Patient', 'Uploaded', 'Size', 'Type', 'Status'],
    filters: ['All uploads', 'Processing', 'Completed', 'Failed'],
  },
  jobs: {
    title: 'Processing jobs',
    singular: 'job',
    description: 'Monitor analysis jobs from upload through completion.',
    icon: 'Workflow',
    fields: ['Job', 'Patient', 'Upload', 'Started', 'Duration', 'Status'],
    filters: ['All jobs', 'Pending', 'Processing', 'Completed', 'Failed'],
  },
  conversations: {
    title: 'Conversations',
    singular: 'conversation',
    description: 'Explore patient sessions and their AI-assisted analysis.',
    icon: 'MessagesSquare',
    fields: ['Conversation', 'Patient', 'Date', 'Duration', 'Messages', 'Status'],
    filters: ['All conversations', 'Analyzed', 'In review'],
  },
  insights: {
    title: 'AI insights',
    singular: 'insight',
    description: 'Clinically relevant patterns surfaced across conversations.',
    icon: 'Sparkles',
    fields: ['Insight', 'Patient', 'Conversation', 'Category', 'Confidence', 'Reviewed'],
    filters: ['All insights', 'Unreviewed', 'Reviewed'],
  },
  evidence: {
    title: 'Evidence library',
    singular: 'evidence',
    description: 'Source passages linked to the insights they support.',
    icon: 'Quote',
    fields: ['Evidence', 'Patient', 'Conversation', 'Linked insight', 'Captured', 'Source'],
    filters: ['All evidence', 'Patient message', 'Clinical note'],
  },
  prompts: {
    title: 'Prompt versions',
    singular: 'prompt',
    description: 'Review the prompt configurations used to generate analyses.',
    icon: 'Layers3',
    fields: ['Version', 'Name', 'Created', 'Used by', 'Owner', 'Status'],
    filters: ['All versions', 'Active', 'Archived'],
  },
}

export const patients = [
  { id: 'PT-2048', name: 'Olivia Rhye', initials: 'OR', color: 'rose', email: 'olivia.rhye@email.com', last: 'Today, 10:42 AM', conversations: 12, status: 'Active', age: 32, since: 'Feb 12, 2024', condition: 'Anxiety', note: 'Patient has shown steady progress with sleep and daily routine.' },
  { id: 'PT-2047', name: 'Phoenix Baker', initials: 'PB', color: 'blue', email: 'phoenix.baker@email.com', last: 'Today, 9:18 AM', conversations: 8, status: 'Active', age: 28, since: 'Mar 04, 2024', condition: 'Stress management', note: 'Exploring work-life boundaries and practical coping strategies.' },
  { id: 'PT-2046', name: 'Lana Steiner', initials: 'LS', color: 'amber', email: 'lana.steiner@email.com', last: 'Yesterday', conversations: 15, status: 'Active', age: 41, since: 'Jan 19, 2024', condition: 'Depression', note: 'Mood has improved since establishing more consistent social support.' },
  { id: 'PT-2045', name: 'Demi Wilkinson', initials: 'DW', color: 'violet', email: 'demi.wilkinson@email.com', last: 'Yesterday', conversations: 6, status: 'Active', age: 35, since: 'Apr 02, 2024', condition: 'Life transitions', note: 'Working through a recent career transition and associated uncertainty.' },
  { id: 'PT-2044', name: 'Candice Wu', initials: 'CW', color: 'green', email: 'candice.wu@email.com', last: 'Dec 22, 2024', conversations: 19, status: 'Active', age: 26, since: 'Nov 11, 2023', condition: 'Anxiety', note: 'Practicing grounding techniques to manage situational anxiety.' },
  { id: 'PT-2043', name: 'Natali Craig', initials: 'NC', color: 'blue', email: 'natali.craig@email.com', last: 'Dec 21, 2024', conversations: 4, status: 'Active', age: 39, since: 'May 20, 2024', condition: 'Relationship stress', note: 'Sessions focus on communication patterns and boundary setting.' },
  { id: 'PT-2042', name: 'Drew Cano', initials: 'DC', color: 'rose', email: 'drew.cano@email.com', last: 'Dec 20, 2024', conversations: 10, status: 'Archived', age: 44, since: 'Aug 15, 2023', condition: 'Grief', note: 'Care plan paused at patient request.' },
  { id: 'PT-2041', name: 'Orlando Diggs', initials: 'OD', color: 'amber', email: 'orlando.diggs@email.com', last: 'Dec 19, 2024', conversations: 9, status: 'Active', age: 30, since: 'Jun 08, 2024', condition: 'Workplace stress', note: 'Building confidence with work-related communication.' },
]

export const uploads = [
  { id: 'UP-8401', name: 'session-notes-dec-24.pdf', patient: 'Olivia Rhye', patientId: 'PT-2048', uploaded: 'Dec 24, 2024', size: '2.4 MB', type: 'PDF document', status: 'Completed', progress: 100 },
  { id: 'UP-8400', name: 'therapy-session-12.wav', patient: 'Phoenix Baker', patientId: 'PT-2047', uploaded: 'Dec 24, 2024', size: '18.6 MB', type: 'Audio recording', status: 'Processing', progress: 68 },
  { id: 'UP-8399', name: 'intake-assessment.docx', patient: 'Lana Steiner', patientId: 'PT-2046', uploaded: 'Dec 23, 2024', size: '840 KB', type: 'Word document', status: 'Completed', progress: 100 },
  { id: 'UP-8398', name: 'session-11-transcript.pdf', patient: 'Demi Wilkinson', patientId: 'PT-2045', uploaded: 'Dec 23, 2024', size: '1.2 MB', type: 'PDF document', status: 'Completed', progress: 100 },
  { id: 'UP-8397', name: 'recording-dec-20.mp3', patient: 'Candice Wu', patientId: 'PT-2044', uploaded: 'Dec 22, 2024', size: '12.1 MB', type: 'Audio recording', status: 'Failed', progress: 0 },
]

export const jobs = [
  { id: 'JB-3901', name: 'Conversation analysis', patient: 'Olivia Rhye', patientId: 'PT-2048', upload: 'session-notes-dec-24.pdf', started: '10:42 AM', duration: '2m 14s', status: 'Completed', progress: 100, detail: 'Transcript extraction and insight generation completed.' },
  { id: 'JB-3900', name: 'Audio transcription', patient: 'Phoenix Baker', patientId: 'PT-2047', upload: 'therapy-session-12.wav', started: '10:18 AM', duration: 'Running', status: 'Processing', progress: 68, detail: 'Audio is being transcribed. This usually takes a few minutes.' },
  { id: 'JB-3899', name: 'Conversation analysis', patient: 'Lana Steiner', patientId: 'PT-2046', upload: 'intake-assessment.docx', started: 'Yesterday', duration: '3m 02s', status: 'Completed', progress: 100, detail: 'Analysis completed and available for review.' },
  { id: 'JB-3898', name: 'Audio transcription', patient: 'Candice Wu', patientId: 'PT-2044', upload: 'recording-dec-20.mp3', started: 'Dec 22', duration: '—', status: 'Failed', progress: 0, detail: 'The audio format could not be processed. Please check the file and retry.' },
  { id: 'JB-3897', name: 'Conversation analysis', patient: 'Natali Craig', patientId: 'PT-2043', upload: 'session-notes-dec-21.pdf', started: 'Dec 21', duration: 'Queued', status: 'Pending', progress: 0, detail: 'This job is waiting for an available processing slot.' },
]

export const conversations = [
  { id: 'CV-7012', name: 'Session 12 · Weekly check-in', patient: 'Olivia Rhye', patientId: 'PT-2048', date: 'Dec 24, 2024', duration: '48 min', messages: 86, status: 'Analyzed', sentiment: 72, summary: 'Olivia shared progress with her sleep routine and discussed a recent moment of workplace anxiety.' },
  { id: 'CV-7011', name: 'Session 08 · Work boundaries', patient: 'Phoenix Baker', patientId: 'PT-2047', date: 'Dec 24, 2024', duration: '52 min', messages: 94, status: 'In review', sentiment: 64, summary: 'A conversation about setting clear boundaries and managing competing work demands.' },
  { id: 'CV-7010', name: 'Session 15 · Finding balance', patient: 'Lana Steiner', patientId: 'PT-2046', date: 'Dec 23, 2024', duration: '45 min', messages: 78, status: 'Analyzed', sentiment: 78, summary: 'Lana reflected on a positive change in her support network and daily energy.' },
  { id: 'CV-7009', name: 'Session 06 · Next steps', patient: 'Demi Wilkinson', patientId: 'PT-2045', date: 'Dec 23, 2024', duration: '50 min', messages: 102, status: 'Analyzed', sentiment: 58, summary: 'Exploration of uncertainty and possible next steps during a career transition.' },
  { id: 'CV-7008', name: 'Session 19 · Grounding tools', patient: 'Candice Wu', patientId: 'PT-2044', date: 'Dec 22, 2024', duration: '47 min', messages: 80, status: 'Analyzed', sentiment: 69, summary: 'Review of grounding strategies and an upcoming family gathering.' },
]

export const prompts = [
  { id: 'PV-006', name: 'Conversation insights', version: 'v2.4', created: 'Dec 18, 2024', used: 248, owner: 'Dr. Alex Rivera', status: 'Active', description: 'Identifies recurring themes, changes over time, and actionable follow-up questions while preserving clinical nuance.' },
  { id: 'PV-005', name: 'Sentiment analysis', version: 'v1.8', created: 'Dec 12, 2024', used: 248, owner: 'Dr. Alex Rivera', status: 'Active', description: 'Evaluates emotional tone throughout a conversation and highlights meaningful shifts with supporting passages.' },
  { id: 'PV-004', name: 'Evidence extraction', version: 'v1.3', created: 'Nov 28, 2024', used: 126, owner: 'Dr. Alex Rivera', status: 'Archived', description: 'Connects generated insights to their source messages for clinician review.' },
]

export const insights = [
  { id: 'IN-2801', title: 'Improved sleep routine', patient: 'Olivia Rhye', patientId: 'PT-2048', conversation: 'CV-7012', category: 'Progress', confidence: '94%', reviewed: 'Needs review', description: 'Patient described following a consistent bedtime routine on most weekdays, with fewer interruptions during the night.' },
  { id: 'IN-2800', title: 'Workplace anxiety pattern', patient: 'Olivia Rhye', patientId: 'PT-2048', conversation: 'CV-7012', category: 'Recurring theme', confidence: '87%', reviewed: 'Reviewed', description: 'Anxiety increased before team meetings, consistent with themes from the previous two sessions.' },
  { id: 'IN-2799', title: 'Boundary setting opportunity', patient: 'Phoenix Baker', patientId: 'PT-2047', conversation: 'CV-7011', category: 'Opportunity', confidence: '91%', reviewed: 'Needs review', description: 'Patient identified difficulty declining last-minute requests and expressed interest in practicing a response.' },
  { id: 'IN-2798', title: 'Growing social support', patient: 'Lana Steiner', patientId: 'PT-2046', conversation: 'CV-7010', category: 'Progress', confidence: '89%', reviewed: 'Reviewed', description: 'Patient described reconnecting with a friend and reported feeling more supported this week.' },
]

export const evidence = [
  { id: 'EV-9101', quote: 'I actually slept through the night four times this week. The little routine we talked about is helping.', patient: 'Olivia Rhye', patientId: 'PT-2048', conversation: 'CV-7012', insight: 'Improved sleep routine', captured: 'Dec 24, 2024 · 10:18 AM', source: 'Patient message' },
  { id: 'EV-9100', quote: 'Before the team meeting, I could feel my chest getting tight. I used the breathing exercise in the hallway.', patient: 'Olivia Rhye', patientId: 'PT-2048', conversation: 'CV-7012', insight: 'Workplace anxiety pattern', captured: 'Dec 24, 2024 · 10:26 AM', source: 'Patient message' },
  { id: 'EV-9099', quote: 'I said I could help, even though I already had too much on my plate. I want to get better at saying no.', patient: 'Phoenix Baker', patientId: 'PT-2047', conversation: 'CV-7011', insight: 'Boundary setting opportunity', captured: 'Dec 24, 2024 · 9:42 AM', source: 'Patient message' },
]

export const messages = [
  { id: '1', sender: 'Therapist', initials: 'AR', time: '10:02 AM', text: 'How has the week felt since we last checked in?' },
  { id: '2', sender: 'Olivia Rhye', initials: 'OR', time: '10:03 AM', text: 'A little steadier, actually. I tried to keep the same bedtime even on the nights I was working late.' },
  { id: '3', sender: 'Therapist', initials: 'AR', time: '10:05 AM', text: 'That sounds like a meaningful change. What did you notice when you were able to keep that routine?' },
  { id: '4', sender: 'Olivia Rhye', initials: 'OR', time: '10:06 AM', text: 'I actually slept through the night four times this week. The little routine we talked about is helping.' },
  { id: '5', sender: 'Therapist', initials: 'AR', time: '10:09 AM', text: 'Four nights is progress worth recognizing. Were there any moments this week that felt more challenging?' },
  { id: '6', sender: 'Olivia Rhye', initials: 'OR', time: '10:11 AM', text: 'The team meeting on Tuesday was hard. I could feel my chest getting tight, but I used the breathing exercise in the hallway.' },
  { id: '7', sender: 'Therapist', initials: 'AR', time: '10:13 AM', text: 'You noticed the feeling and chose a tool that has been working for you. What happened after the exercise?' },
]

export const activity = [
  { title: 'Analysis completed', detail: 'Session 12 · Olivia Rhye', time: '12 min ago', icon: 'Sparkles', tone: 'purple' },
  { title: 'New recording uploaded', detail: 'Phoenix Baker · 18.6 MB', time: '34 min ago', icon: 'Upload', tone: 'blue' },
  { title: 'Insight reviewed', detail: 'Lana Steiner · “Growing social support”', time: '1 hour ago', icon: 'Check', tone: 'green' },
  { title: 'New patient added', detail: 'Orlando Diggs', time: 'Yesterday', icon: 'UserPlus', tone: 'amber' },
]
