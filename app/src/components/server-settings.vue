<script>
import { reactive } from 'vue'

// The online panel unmounts when a failed probe switches the app to demo mode.
// Keeping status in module scope lets the demo-banner instance show the result.
const sharedStatus = reactive({ value: '' })
</script>

<script setup>
import { computed, ref } from 'vue'
import { demoState, probeBackend } from '../demo-mode.js'
import {
  clearApiBaseUrl,
  getApiBaseSource,
  getApiBaseUrl,
  setApiBaseUrl,
} from '../server-config.js'

defineProps({
  compact: {
    type: Boolean,
    default: false,
  },
})

const currentBase = ref(getApiBaseUrl())
const currentSource = ref(getApiBaseSource())
const draft = ref(currentBase.value)
const error = ref('')
const status = computed({
  get: () => sharedStatus.value,
  set: (value) => {
    sharedStatus.value = value
  },
})

const currentLabel = computed(() => {
  if (currentSource.value === 'manual') {
    return `手动设置：${currentBase.value}`
  }
  if (currentSource.value === 'built-in') {
    return `内置默认（在线）：${currentBase.value}`
  }
  return '同源（当前页面）'
})
const helpText =
  '留空=同源；手机演示：电脑用 STEPWHERE_CORS_ORIGINS=* uvicorn server.main:app --host 0.0.0.0 --port 8000 启动，手机与电脑同一 Wi-Fi，填 http://<电脑局域网IP>:8000'

async function saveAndRetry() {
  error.value = ''
  status.value = ''
  try {
    const saved = setApiBaseUrl(draft.value)
    currentBase.value = getApiBaseUrl()
    currentSource.value = getApiBaseSource()
    draft.value = saved
    status.value = '已保存，正在重试连接…'
    await probeBackend()
    status.value = demoState.demoMode
      ? '连接失败，仍处于演示模式。'
      : '连接成功。'
  } catch (err) {
    error.value = err.message
  }
}

async function restoreDefault() {
  error.value = ''
  status.value = ''
  clearApiBaseUrl()
  currentBase.value = getApiBaseUrl()
  currentSource.value = getApiBaseSource()
  draft.value = ''
  const fallbackName =
    currentSource.value === 'built-in' ? '内置默认地址' : '同源'
  status.value = `已恢复${fallbackName}，正在重试连接…`
  await probeBackend()
  status.value = demoState.demoMode
    ? `${fallbackName}连接失败，仍处于演示模式。`
    : `${fallbackName}连接成功。`
}
</script>

<template>
  <details class="server-settings" :class="{ compact }">
    <summary>服务器地址</summary>
    <div class="server-settings-panel">
      <p class="server-current">当前生效地址：{{ currentLabel }}</p>
      <label class="field">
        <span>后端地址</span>
        <input
          v-model="draft"
          type="url"
          inputmode="url"
          autocomplete="off"
          placeholder="http://192.168.1.10:8000"
        />
      </label>
      <p class="muted server-help">{{ helpText }}</p>
      <p v-if="error" class="error inline-error" role="alert">{{ error }}</p>
      <p v-if="status" class="muted server-status" role="status">{{ status }}</p>
      <div class="server-settings-actions">
        <button type="button" @click="saveAndRetry">保存并重试</button>
        <button type="button" class="secondary" @click="restoreDefault">恢复默认</button>
      </div>
    </div>
  </details>
</template>
