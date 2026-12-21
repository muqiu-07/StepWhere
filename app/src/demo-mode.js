import { reactive, readonly } from 'vue'
import demoCase from './fixtures/demo-case.json'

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
      const response = await fetch('/api/health', {
        method: 'GET',
        cache: 'no-store',
        signal: controller.signal,
      })
      if (!response.ok) {
        throw new Error(`health ${response.status}`)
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
