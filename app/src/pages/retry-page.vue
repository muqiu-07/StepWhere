<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  assignVariant,
  getAttempt,
  rememberAttemptId,
  retry,
} from '../api-client.js'
import HintCard from '../components/hint-card.vue'
import MathText from '../components/math-text.vue'
import StepChain from '../components/step-chain.vue'
import StepEditor from '../components/step-editor.vue'

const route = useRoute()
const router = useRouter()
const activeAttemptId = ref(String(route.query.attempt || ''))
const k = ref(Number(route.query.k) || 0)
const lockedSteps = ref([])
const editableSteps = ref([])
const hint = ref(null)
const firstError = ref(null)
const result = ref('')
const error = ref('')
const loading = ref(true)
const submitting = ref(false)
const variantLoading = ref(false)
const variant = ref(null)
const variantMessage = ref('')
const variantError = ref('')
let rowKey = 1

const canSubmit = computed(
  () =>
    !submitting.value &&
    result.value !== 'correct' &&
    editableSteps.value.length > 0 &&
    editableSteps.value.every((step) => String(step.content || '').trim()),
)
const currentStepText = computed(
  () =>
    editableSteps.value.find((step) => Number(step.seq) === k.value)?.content ||
    '',
)

function splitAtFirstError(values, errorK) {
  if (!Number.isInteger(errorK) || errorK < 1 || errorK > values.length) {
    throw new Error('无法确定可重写的首错位置，请返回定位页重新诊断。')
  }
  k.value = errorK
  lockedSteps.value = values.slice(0, errorK - 1).map((step, index) => ({
    ...step,
    seq: index + 1,
  }))
  editableSteps.value = values.slice(errorK - 1).map((step, index) => ({
    ...step,
    _key: step._key || `retry-${rowKey++}`,
    seq: errorK + index,
    content: step.content || '',
  }))
}

async function loadAttempt() {
  if (!activeAttemptId.value) {
    error.value = '缺少 attempt 参数，请先从采集页开始。'
    loading.value = false
    return
  }
  try {
    const data = await getAttempt(activeAttemptId.value)
    rememberAttemptId(activeAttemptId.value)
    result.value =
      data.attempt.result === 'pending' ? '' : data.attempt.result
    if (result.value === 'correct') {
      hint.value = null
      firstError.value = null
      return
    }
    const errorK = Number(route.query.k) || data.first_error?.k
    splitAtFirstError(data.steps, errorK)
    hint.value = data.hint
    firstError.value = data.first_error
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function fullChainPayload() {
  return [...lockedSteps.value, ...editableSteps.value]
    .sort((left, right) => left.seq - right.seq)
    .map((step, index) => ({
      seq: index + 1,
      content: String(step.content).trim(),
    }))
}

async function submitRewrite() {
  if (!canSubmit.value) {
    error.value = '请补全第 k 步及之后的步骤，再提交重写。'
    return
  }
  submitting.value = true
  error.value = ''
  const submittedSteps = fullChainPayload()
  try {
    const response = await retry(activeAttemptId.value, submittedSteps)
    result.value = response.result
    activeAttemptId.value = response.attempt.attempt_id
    rememberAttemptId(activeAttemptId.value)

    if (response.result === 'correct') {
      hint.value = null
      firstError.value = null
      await router.replace({
        path: '/retry',
        query: { attempt: activeAttemptId.value, k: k.value },
      })
    } else if (response.result === 'incorrect') {
      firstError.value = response.first_error
      hint.value = response.hint
      const nextK = response.first_error?.k || k.value
      splitAtFirstError(submittedSteps, nextK)
      await router.replace({
        path: '/retry',
        query: { attempt: activeAttemptId.value, k: nextK },
      })
    } else {
      firstError.value = null
      hint.value = null
    }
  } catch (err) {
    error.value = err.message
  } finally {
    submitting.value = false
  }
}

async function allocateVariant() {
  variantLoading.value = true
  variantError.value = ''
  variantMessage.value = ''
  try {
    const response = await assignVariant(activeAttemptId.value)
    variant.value = response.variant
    variantMessage.value =
      response.message || (response.variant ? '已分配变式' : '暂无变式')
  } catch (err) {
    variantError.value = err.message
  } finally {
    variantLoading.value = false
  }
}

function startVariant() {
  if (!variant.value) {
    return
  }
  router.push({ path: '/capture', query: { case: variant.value.case_id } })
}

onMounted(loadAttempt)
</script>

<template>
  <section>
    <div class="card">
      <p class="eyebrow">第 7 步 · 重写验证</p>
      <h2>重写第 {{ k || 'k' }} 步</h2>
      <p v-if="loading" class="muted">正在加载提示与步骤…</p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </div>

    <HintCard
      v-if="firstError && hint"
      :hint="hint"
      :step-text="currentStepText"
    />

    <div v-if="!loading && lockedSteps.length" class="card">
      <span class="badge">已锁定</span>
      <h3>第 {{ k }} 步之前不可修改</h3>
      <StepChain :steps="lockedSteps" />
    </div>

    <div v-if="!loading && k" class="card">
      <h3>从第 {{ k }} 步起可修改</h3>
      <StepEditor
        :steps="editableSteps"
        :start-seq="k"
        @update:steps="editableSteps = $event"
      />
      <div class="actions">
        <button type="button" :disabled="!canSubmit" @click="submitRewrite">
          {{ submitting ? '正在验证…' : '提交重写' }}
        </button>
      </div>
    </div>

    <div v-if="result === 'correct'" class="card">
      <p class="eyebrow">重写验证通过</p>
      <h2>已修正</h2>
      <button type="button" :disabled="variantLoading" @click="allocateVariant">
        {{ variantLoading ? '正在匹配…' : '分配变式' }}
      </button>
      <p v-if="variantMessage" class="notice">{{ variantMessage }}</p>
      <p v-if="variantError" class="error" role="alert">{{ variantError }}</p>
      <div v-if="variant" class="variant-card">
        <p class="eyebrow">{{ variant.case_id }}</p>
        <h3><MathText :text="variant.title" /></h3>
        <p><MathText :text="variant.stem" /></p>
        <button type="button" @click="startVariant">进入变式采集</button>
      </div>
    </div>

    <div v-else-if="result === 'incorrect'" class="card">
      <h2>仍有错误：从第 {{ firstError?.k }} 步开始错</h2>
      <p><strong>错误类型：</strong>{{ firstError?.error_type }}</p>
      <p><strong>证据：</strong><MathText :text="firstError?.evidence || ''" /></p>
      <p class="muted">可以继续修改并再次提交。</p>
    </div>

    <div v-else-if="result === 'incomplete'" class="card">
      <h2>暂时无法判定</h2>
      <p>请返回校对页检查漏步或步骤文本，再重新尝试。</p>
      <router-link :to="{ path: '/review', query: { attempt: activeAttemptId } }">
        返回校对
      </router-link>
    </div>
  </section>
</template>
