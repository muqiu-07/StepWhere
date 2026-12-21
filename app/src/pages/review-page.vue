<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getAttempt, rememberAttemptId, saveSteps } from '../api-client.js'
import StepChain from '../components/step-chain.vue'
import StepEditor from '../components/step-editor.vue'

const route = useRoute()
const router = useRouter()
const attemptId = String(route.query.attempt || '')
const attempt = ref(null)
const steps = ref([])
const loading = ref(true)
const saving = ref(false)
const error = ref('')
let rowKey = 1

const invalidSteps = computed(
  () =>
    !steps.value.length ||
    steps.value.some((step) => !String(step.content || '').trim()),
)

function toEditorRows(values) {
  return values.map((step, index) => ({
    _key: `review-${rowKey++}`,
    seq: index + 1,
    content: step.content,
  }))
}

async function loadAttempt() {
  if (!attemptId) {
    error.value = '缺少 attempt 参数，请先完成采集。'
    loading.value = false
    return
  }
  try {
    const data = await getAttempt(attemptId)
    attempt.value = data.attempt
    steps.value = toEditorRows(data.steps)
    rememberAttemptId(attemptId)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function saveAndDiagnose() {
  if (invalidSteps.value || saving.value) {
    error.value = '请先删除空行或补全步骤内容。'
    return
  }
  saving.value = true
  error.value = ''
  try {
    const payload = steps.value.map((step, index) => ({
      seq: index + 1,
      content: step.content.trim(),
    }))
    await saveSteps(attemptId, payload)
    await router.push({ path: '/diagnose', query: { attempt: attemptId } })
  } catch (err) {
    error.value = err.message
  } finally {
    saving.value = false
  }
}

onMounted(loadAttempt)
</script>

<template>
  <section class="card">
    <p class="eyebrow">第 2–3 步 · 切分与校对</p>
    <h2>确认你的步骤链</h2>
    <p v-if="attempt" class="muted">
      作答 {{ attempt.attempt_id }} · 当前状态 {{ attempt.status }}
    </p>

    <p v-if="loading" class="muted">正在加载步骤…</p>
    <template v-else-if="attempt">
      <h3>步骤预览</h3>
      <StepChain :steps="steps" />

      <h3>编辑步骤</h3>
      <StepEditor :steps="steps" @update:steps="steps = $event" />
      <p v-if="invalidSteps" class="error">步骤链不能为空，且每一行都必须有内容。</p>
    </template>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <div class="actions">
      <button
        type="button"
        :disabled="loading || saving || invalidSteps || !attempt"
        @click="saveAndDiagnose"
      >
        {{ saving ? '正在保存…' : '保存并诊断' }}
      </button>
    </div>
  </section>
</template>
