<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ATTEMPT_CHANGED_EVENT,
  ATTEMPT_STORAGE_KEY,
  getRememberedAttemptId,
} from './api-client.js'

const route = useRoute()
const router = useRouter()
const hasAttempt = ref(Boolean(getRememberedAttemptId()))
const notice = ref('')
const steps = [
  { path: '/capture', label: '采集' },
  { path: '/review', label: '校对' },
  { path: '/diagnose', label: '定位' },
  { path: '/retry', label: '重写' },
]

function syncAttempt() {
  hasAttempt.value = Boolean(getRememberedAttemptId())
  if (hasAttempt.value) {
    notice.value = ''
  }
}

function handleStorage(event) {
  if (event.key === ATTEMPT_STORAGE_KEY) {
    syncAttempt()
  }
}

function navigate(path, event) {
  if (path !== '/capture' && !hasAttempt.value) {
    event.preventDefault()
    notice.value = '请先完成采集并切分，再进入后续步骤。'
    return
  }
  event.preventDefault()
  router.push(path)
}

const activePath = computed(() => route.path)

onMounted(() => {
  syncAttempt()
  window.addEventListener(ATTEMPT_CHANGED_EVENT, syncAttempt)
  window.addEventListener('storage', handleStorage)
})

onBeforeUnmount(() => {
  window.removeEventListener(ATTEMPT_CHANGED_EVENT, syncAttempt)
  window.removeEventListener('storage', handleStorage)
})
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <div>
        <p class="eyebrow">可追溯的学习诊断</p>
        <h1>第几步 StepWhere</h1>
      </div>
      <nav class="step-nav" aria-label="主链导航">
        <a
          v-for="item in steps"
          :key="item.path"
          :href="`#${item.path}`"
          class="nav-item"
          :class="{
            active: activePath === item.path,
            disabled: item.path !== '/capture' && !hasAttempt,
          }"
          @click="navigate(item.path, $event)"
        >
          {{ item.label }}
        </a>
      </nav>
    </header>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>
    <main class="page-container">
      <router-view />
    </main>
  </div>
</template>
