import findingsJson from '../../../sample-data/findings.json'
import messagesJson from '../../../sample-data/messages.json'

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
  return { findings, themeCounts }
}
