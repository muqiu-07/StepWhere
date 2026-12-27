export const API_BASE_KEY = 'stepwhere_api_base'

const BASE_URL_PATTERN =
  /^(https?):\/\/(\[[0-9a-f:]+\]|[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?)(?::(\d{1,5}))?$/i

function normalizeDefaultBase(raw) {
  return String(raw ?? '').trim().replace(/\/+$/, '')
}

const BUILT_IN_API_BASE = normalizeDefaultBase(
  import.meta.env.VITE_DEFAULT_API_BASE,
)

function getManualApiBaseUrl() {
  try {
    return localStorage.getItem(API_BASE_KEY) || ''
  } catch {
    return ''
  }
}

export function getBuiltInApiBaseUrl() {
  return BUILT_IN_API_BASE
}

export function getApiBaseSource() {
  if (getManualApiBaseUrl()) {
    return 'manual'
  }
  if (BUILT_IN_API_BASE) {
    return 'built-in'
  }
  return 'same-origin'
}

export function getApiBaseUrl() {
  return getManualApiBaseUrl() || BUILT_IN_API_BASE || ''
}

export function setApiBaseUrl(raw) {
  const value = String(raw ?? '').trim().replace(/\/+$/, '')
  if (!value) {
    clearApiBaseUrl()
    return ''
  }
  if (/\s/.test(value)) {
    throw new Error('服务器地址不能包含空白字符。')
  }
  const match = value.match(BASE_URL_PATTERN)
  if (!match) {
    throw new Error(
      '服务器地址格式不正确，请输入 http:// 或 https:// 开头的 host[:port]，不要包含路径或查询。',
    )
  }
  if (match[3] && (Number(match[3]) < 1 || Number(match[3]) > 65535)) {
    throw new Error('服务器端口必须在 1 到 65535 之间。')
  }
  try {
    localStorage.setItem(API_BASE_KEY, value)
  } catch {
    throw new Error('无法保存服务器地址，请检查浏览器存储权限。')
  }
  return value
}

export function clearApiBaseUrl() {
  try {
    localStorage.removeItem(API_BASE_KEY)
  } catch {
    // Clearing an unavailable store is already the desired state.
  }
}

export function apiUrl(path) {
  return `${getApiBaseUrl()}${path}`
}
