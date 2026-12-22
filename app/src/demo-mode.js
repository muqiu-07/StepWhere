import { reactive, readonly } from 'vue'
import demoCase from './fixtures/demo-case.json'
import { apiUrl } from './server-config.js'

export const DEMO_NOTICE = '演示模式 / 非真实诊断'

const state = reactive({
  ready: false,
  checking: false,
  demoMode: false,
  notice: DEMO_NOTICE,
})

let probePromise = null
let monitorTimer = null

export const demoState = readonly(state)
export { demoCase }

export function activateDemoMode() {
  state.ready = true
  state.demoMode = true
  state.notice = DEMO_NOTICE
}

export function leaveDemoMode() {
  state.ready = true
  state.demoMode = false
}

export async function probeBackend() {
  if (probePromise) {
    return probePromise
  }
  state.checking = true
  probePromise = (async () => {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 2500)
    try {
      const response = await fetch(apiUrl('/api/health'), {
        method: 'GET',
        cache: 'no-store',
        signal: controller.signal,
      })
      if (!response.ok) {
        throw new Error(`health ${response.status}`)
      }
      // 静态托管 / Capacitor 壳的 html5mode 会把 /api/health 回退成 index.html（200 text/html），
      // 必须确认响应是 JSON 且 ok===true，否则不能当作后端在线。
      const contentType = (response.headers.get('content-type') || '').toLowerCase()
      const text = await response.text()
      let payload = null
      try {
        payload = JSON.parse(text)
      } catch {
        payload = null
      }
      if (!contentType.includes('json') || !payload || payload.ok !== true) {
        throw new Error('health response is not json')
      }
      leaveDemoMode()
      return true
    } catch {
      activateDemoMode()
      return false
    } finally {
      clearTimeout(timer)
      state.checking = false
      probePromise = null
    }
  })()
  return probePromise
}

export function startDemoMonitoring(intervalMs = 8000) {
  stopDemoMonitoring()
  void probeBackend()
  monitorTimer = setInterval(() => {
    void probeBackend()
  }, intervalMs)
}

export function stopDemoMonitoring() {
  if (monitorTimer !== null) {
    clearInterval(monitorTimer)
    monitorTimer = null
  }
}
