<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ATTEMPT_CHANGED_EVENT,
  ATTEMPT_STORAGE_KEY,
  getRememberedAttemptId,
} from './api-client.js'
import {
  demoCase,
  demoState,
  startDemoMonitoring,
  stopDemoMonitoring,
} from './demo-mode.js'
import DemoBanner from './components/demo-banner.vue'
import HintCard from './components/hint-card.vue'
import ImagePicker from './components/image-picker.vue'
import MathText from './components/math-text.vue'
import ServerSettings from './components/server-settings.vue'
import StepChain from './components/step-chain.vue'

const route = useRoute()
const router = useRouter()
const hasAttempt = ref(Boolean(getRememberedAttemptId()))
const notice = ref('')
const steps = [
  { path: '/capture', label: '采集' },
  { path: '/review', label: '校对' },
  { path: '/diagnose', label: '定位' },
  { path: '/retry', label: '重写' },
  { path: '/log', label: '日志' },
]
const protectedPaths = new Set(['/review', '/diagnose', '/retry'])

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
  event.preventDefault()
  if (
    !demoState.demoMode &&
    protectedPaths.has(path) &&
    !hasAttempt.value
  ) {
    notice.value = '请先完成采集并切分，再进入后续步骤。'
    return
  }
  notice.value = ''
  router.push(path)
}

const activePath = computed(() => route.path)
const isDisabled = (path) =>
  !demoState.demoMode && protectedPaths.has(path) && !hasAttempt.value
const demoHintStepText = computed(() => {
  const k = demoCase.first_error?.k || demoCase.hint?.k
  return demoCase.student_steps?.find((step) => step.seq === k)?.content || ''
})

onMounted(() => {
  syncAttempt()
  startDemoMonitoring()
  window.addEventListener(ATTEMPT_CHANGED_EVENT, syncAttempt)
  window.addEventListener('storage', handleStorage)
})

onBeforeUnmount(() => {
  stopDemoMonitoring()
  window.removeEventListener(ATTEMPT_CHANGED_EVENT, syncAttempt)
  window.removeEventListener('storage', handleStorage)
})
</script>

<template>
  <div class="app-shell" :class="{ 'demo-active': demoState.demoMode }">
    <DemoBanner />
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
            disabled: isDisabled(item.path),
          }"
          @click="navigate(item.path, $event)"
        >
          {{ item.label }}
        </a>
      </nav>
    </header>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>

    <main class="page-container">
      <div v-if="!demoState.ready" class="card">
        <p class="muted">正在检查后端连接…</p>
      </div>

      <section v-else-if="demoState.demoMode" class="demo-readonly">
        <template v-if="activePath === '/' || activePath === '/capture'">
          <div class="card">
            <p class="eyebrow">只读示例 · 演示模式</p>
            <h2><MathText :text="demoCase.case.title" /></h2>
            <p><MathText :text="demoCase.case.stem" /></p>
            <p v-if="demoCase.notice && demoCase.notice !== demoState.notice" class="muted">
              {{ demoCase.notice }}
            </p>
          </div>
          <div class="card">
            <p class="eyebrow">只读示例 · 演示模式</p>
            <ImagePicker demo />
          </div>
          <div class="card">
            <p class="eyebrow">只读示例 · 演示模式</p>
            <h3>学生步骤链</h3>
            <StepChain :steps="demoCase.student_steps" />
          </div>
          <div class="card practice-demo-entry">
            <h3>离线演练</h3>
            <p class="muted">
              连续练习 10 道演练题需要后端加载演练题库；请使用离线启动器。
            </p>
            <a href="#/practice">进入离线演练</a>
          </div>
        </template>

        <div v-else-if="activePath === '/review'" class="card">
          <p class="eyebrow">只读示例 · 演示模式</p>
          <h2>学生步骤链</h2>
          <p class="notice">演示模式：校对页只读展示示例步骤，不保存</p>
          <StepChain :steps="demoCase.student_steps" />
        </div>

        <template v-else-if="activePath === '/diagnose'">
          <div class="card">
            <p class="eyebrow">只读示例 · 演示模式</p>
            <h2>首错示例</h2>
            <template v-if="demoCase.first_error">
              <h3>从第 {{ demoCase.first_error.k }} 步开始错</h3>
              <p><strong>错误类型：</strong>{{ demoCase.first_error.error_type }}</p>
              <p><strong>证据：</strong><MathText :text="demoCase.first_error.evidence" /></p>
            </template>
            <p v-else class="muted">演示模式：本示例没有首错。</p>
          </div>
          <div v-if="demoCase.first_error && demoCase.hint" class="demo-hint">
            <p class="eyebrow">只读示例 · 演示模式</p>
            <HintCard
              :hint="demoCase.hint"
              :step-text="demoHintStepText"
            />
          </div>
        </template>

        <template v-else-if="activePath === '/retry'">
          <div class="card">
            <p class="eyebrow">只读示例 · 演示模式</p>
            <h2>参考步骤</h2>
            <p class="notice">演示模式：重写页只读展示参考步骤，不保存</p>
            <StepChain :steps="demoCase.reference_steps" />
          </div>
        </template>

        <div v-else-if="activePath === '/log'" class="card">
          <p class="eyebrow">只读示例 · 演示模式</p>
          <h2>日志</h2>
          <p class="muted">演示模式不产生作答记录，不写入数据库</p>
        </div>

        <div v-else-if="activePath === '/practice'" class="card">
          <p class="eyebrow">只读示例 · 演示模式</p>
          <h2>离线演练</h2>
          <p class="notice">
            当前后端不可用，无法开始演练。请使用 StepWhere-Offline.exe 或离线启动器启动本机演练服务。
          </p>
        </div>
      </section>

      <template v-else>
        <div class="online-settings-shell">
          <ServerSettings compact />
        </div>
        <router-view />
      </template>
    </main>
  </div>
</template>
