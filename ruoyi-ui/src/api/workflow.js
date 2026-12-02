import { getToken } from '@/utils/auth'

const base = (process.env.VUE_APP_PYTHON_API_URL || '/python').replace(/\/$/, '')

export async function workflowRequest(datasetId, path, options = {}) {
  const headers = { Authorization: `Bearer ${getToken() || ''}` }
  if (options.body && !(options.body instanceof FormData)) headers['Content-Type'] = 'application/json'
  const response = await fetch(`${base}/workflow/datasets/${encodeURIComponent(datasetId)}/${path}`, {
    method: options.method || 'GET', headers,
    body: options.body instanceof FormData ? options.body : options.body && JSON.stringify(options.body)
  })
  if (options.blob && response.ok) return response.blob()
  const parsed = await response.json().catch(() => ({}))
  if (!response.ok || parsed.code !== 200) throw new Error(parsed.msg || `HTTP ${response.status}`)
  return parsed.data
}
