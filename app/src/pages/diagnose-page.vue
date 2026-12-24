<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { diagnose, getAttempt, rememberAttemptId } from '../api-client.js'
import HintCard from '../components/hint-card.vue'
import MathText from '../components/math-text.vue'

const route = useRoute()
const router = useRouter()
const attemptId = String(route.query.attempt || '')
const state = ref(null)
const loading = ref(true)
const error = ref('')

const status = computed(() => state.value?.diagnosis_status || '')
const firstError = computed(() => state.value?.first_error || null)
const hint = computed(() => state.value?.hint || null)
const stepText = computed(() => {
  const k = firstError.value?.k
  return (
    state.value?.steps?.find((step) => step.seq === k)?.content || ''
  )
})

async function loadAndDiagnose() {
  if (!attemptId) {
    error.value = '缺少 attempt 参数，请先完成采集。'
    loading.value = false
    return
  }
  try {
    let data = await getAttempt(attemptId)
    rememberAttemptId(attemptId)
    if (!data.align) {
      const diagnosed = await diagnose(attemptId)
      data = { ...data, ...diagnosed }
    }
    state.value = data
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function goRetry() {
  if (!firstError.value) {
    return
  }
  router.push({
    path: '/retry',
    query: { attempt: attemptId, k: firstError.value.k },
  })
}

onMounted(loadAndDiagnose)
</script>

<template>
  <section>
    <div class="card">
      <p class="eyebrow">第 4–6 步 · 对齐、定位与提示</p>
      <h2>诊断结果</h2>
      <p v-if="loading" class="muted">正在对齐并定位首错…</p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </div>

    <template v-if="!loading && !error && state">
      <div v-if="status === 'auto' && firstError" class="card">
        <p class="eyebrow">自动定位</p>
        <h2>从第 {{ firstError.k }} 步开始错</h2>
        <div class="metric-grid">
          <div class="metric">
            <span class="muted">错误类型</span>
            <strong>{{ firstError.error_type }}</strong>
          </div>
          <div class="metric">
            <span class="muted">置信度</span>
            <strong>{{ firstError.confidence }}</strong>
          </div>
        </div>
        <p><strong>证据：</strong><MathText :text="firstError.evidence" /></p>
        <p v-if="firstError.confidence < 0.6" class="notice">
          自动定位把握不大，请自行核对
        </p>
        <div class="actions">
          <button type="button" @click="goRetry">重写第 {{ firstError.k }} 步</button>
        </div>
      </div>

      <div v-else-if="status === 'no_error'" class="card">
        <h2>未发现错误</h2>
        <p class="muted">当前步骤链与参考文本一致。</p>
      </div>

      <div v-else-if="status === 'manual_review'" class="card">
        <h2>自动定位把握不足，请回到校对页检查步骤</h2>
        <p class="muted">P1 暂不提供手动选步，请先核对切分、漏步和步骤文本。</p>
        <router-link :to="{ path: '/review', query: { attempt: attemptId } }">
          返回校对
        </router-link>
      </div>

      <HintCard v-if="firstError && hint" :hint="hint" :step-text="stepText" />
    </template>
  </section>
</template>
