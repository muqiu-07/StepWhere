import {
  activateDemoMode,
  leaveDemoMode,
  probeBackend,
} from './demo-mode.js'
import { apiUrl } from './server-config.js'

export const ATTEMPT_STORAGE_KEY = 'stepwhere_attempt_id'
export const ATTEMPT_CHANGED_EVENT = 'stepwhere-attempt-changed'

let memoryLearnerId = null

function storageGet(key) {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

function storageSet(key, value) {
  try {
    localStorage.setItem(key, value)
  } catch {
    // The page still remains usable if storage is unavailable.
  }
}

function randomHex(byteCount) {
  const bytes = new Uint8Array(byteCount)
  if (globalThis.crypto?.getRandomValues) {
    globalThis.crypto.getRandomValues(bytes)
  } else {
    for (let index = 0; index < byteCount; index += 1) {
      bytes[index] = Math.floor(Math.random() * 256)
    }
  }
  return Array.from(bytes, (value) => value.toString(16).padStart(2, '0')).join('')
}

export function getLearnerId() {
  const stored = storageGet('stepwhere_learner_id')
  if (/^anon_[0-9a-f]{10}$/.test(stored || '')) {
    return stored
  }
  if (/^anon_[0-9a-f]{10}$/.test(memoryLearnerId || '')) {
    return memoryLearnerId
  }
  const created = `anon_${randomHex(5)}`
  memoryLearnerId = created
  storageSet('stepwhere_learner_id', created)
  return created
}

export function getRememberedAttemptId() {
  return storageGet(ATTEMPT_STORAGE_KEY) || ''
}

export function rememberAttemptId(attemptId) {
  if (!attemptId) {
    return
  }
  storageSet(ATTEMPT_STORAGE_KEY, attemptId)
  window.dispatchEvent(new Event(ATTEMPT_CHANGED_EVENT))
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {})
  if (options.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  let response
  try {
    response = await fetch(apiUrl(path), { ...options, headers })
  } catch {
    activateDemoMode()
    void probeBackend()
    throw new Error('无法连接后端，已进入只读演示模式。')
  }
  leaveDemoMode()
  const text = await response.text()
  const contentType = (response.headers.get('content-type') || '').toLowerCase()
  let payload = null
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = null
    }
  }
  // 离线壳（Capacitor html5mode）或静态服务器会把 /api/* 回退成 index.html 并返回 200 text/html，
  // 这类响应不是后端 JSON，必须按“后端不可用”处理并进入只读演示模式。
  if (response.ok && (contentType.includes('text/html') || (text && payload === null))) {
    activateDemoMode()
    void probeBackend()
    throw new Error('无法连接后端，已进入只读演示模式。')
  }
  if (!response.ok) {
    let detail = payload?.detail
    if (Array.isArray(detail)) {
      detail = detail.map((item) => item.msg || JSON.stringify(item)).join('；')
    }
    const requestError = new Error(
      detail || payload || `请求失败（HTTP ${response.status}）`,
    )
    requestError.status = response.status
    throw requestError
  }
  return payload
}

export function getCases() {
  return request('/api/cases')
}

export function getCase(caseId) {
  return request(`/api/cases/${encodeURIComponent(caseId)}`)
}

export function createCustomCase(payload) {
  return request('/api/cases', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function createAttempt(rawInput, caseId) {
  return request('/api/attempts', {
    method: 'POST',
    body: JSON.stringify({
      case_id: caseId,
      raw_input: rawInput,
      learner_id: getLearnerId(),
    }),
  })
}

export function getAttempt(attemptId) {
  return request(`/api/attempts/${encodeURIComponent(attemptId)}`)
}

export function saveSteps(attemptId, steps) {
  return request(`/api/attempts/${encodeURIComponent(attemptId)}/steps`, {
    method: 'PUT',
    body: JSON.stringify({ steps }),
  })
}

export function diagnose(attemptId) {
  return request(`/api/attempts/${encodeURIComponent(attemptId)}/diagnose`, {
    method: 'POST',
  })
}

export function retry(attemptId, steps) {
  return request(`/api/attempts/${encodeURIComponent(attemptId)}/retry`, {
    method: 'POST',
    body: JSON.stringify({ steps }),
  })
}

export function assignVariant(attemptId) {
  return request(`/api/attempts/${encodeURIComponent(attemptId)}/variant`, {
    method: 'POST',
  })
}

export function getMistakeLogs(learnerId) {
  return request(`/api/learners/${encodeURIComponent(learnerId)}/mistakes`)
}
