const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || ''

function readCookie(name) {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`))
  return match ? decodeURIComponent(match[1]) : ''
}

export async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {})
  const isForm = options.body instanceof FormData
  if (!isForm && options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const method = (options.method || 'GET').toUpperCase()
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
    const csrf = readCookie('csrftoken')
    if (csrf) headers.set('X-CSRFToken', csrf)
  }
  const response = await fetch(`${API_BASE_URL}/api/v1${path}`, {
    ...options, method, headers, credentials: 'include',
  })
  const payload = await response.json().catch(() => ({}))
  if (!response.ok || payload.success === false) {
    if (response.status === 401 || response.status === 403) {
      throw new Error('Your session may have expired. Sign in through the Django login page, then refresh this dashboard.')
    }
    const detail = payload.message || payload.detail || (payload.data && JSON.stringify(payload.data))
    throw new Error(detail || `Request failed (${response.status})`)
  }
  return Object.prototype.hasOwnProperty.call(payload, 'data') ? payload.data : payload
}

export const api = {
  programs: () => apiRequest('/interviews/programs/'),
  createProgram: (body) => apiRequest('/interviews/programs/', { method: 'POST', body: JSON.stringify(body) }),
  startRound: (programId, roundId) => apiRequest(`/interviews/programs/${programId}/rounds/${roundId}/start/`, { method: 'POST', body: '{}' }),
  roundQuestions: (programId, roundId) => apiRequest(`/interviews/programs/${programId}/rounds/${roundId}/questions/`),
  retryRound: (programId, roundId) => apiRequest(`/interviews/programs/${programId}/rounds/${roundId}/retry/`, { method: 'POST', body: '{}' }),
  answer: (programId, roundId, questionId, answerText) => apiRequest(`/interviews/programs/${programId}/rounds/${roundId}/questions/${questionId}/answer/`, { method: 'POST', body: JSON.stringify({ answer_text: answerText }) }),
  completeRound: (programId, roundId) => apiRequest(`/interviews/programs/${programId}/rounds/${roundId}/complete/`, { method: 'POST', body: '{}' }),
  report: (programId) => apiRequest(`/interviews/programs/${programId}/report/`),
  resumes: () => apiRequest('/resumes/'),
  uploadResume: (file) => { const body = new FormData(); body.append('file', file); return apiRequest('/resumes/', { method: 'POST', body }) },
  problems: () => apiRequest('/coding/problems/'),
  problem: (id) => apiRequest(`/coding/problems/${id}/`),
  submitCode: (problem, code) => apiRequest('/coding/submissions/', { method: 'POST', body: JSON.stringify({ problem, code, language: 'python' }) }),
  submissions: () => apiRequest('/coding/submissions/'),
  logout: () => apiRequest('/auth/logout/', { method: 'POST', body: '{}' }),
}
