<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  assignVariant,
  createAttempt,
  diagnose,
  getCases,
  rememberAttemptId,
  retry,
  saveSteps,
} from '../api-client.js'
import HintCard from '../components/hint-card.vue'
import MathText from '../components/math-text.vue'
import StepChain from '../components/step-chain.vue'
import StepEditor from '../components/step-editor.vue'

const cases = ref([])
const selectedCaseId = ref('')
const rawInput = ref('')
const attemptId = ref('')
const steps = ref([])
const diagnosis = ref(null)
const k = ref(0)
const lockedSteps = ref([])
const editableSteps = ref([])
const retryResult = ref('')
const retryEvidence = ref('')
const variant = ref(null)
const variantMessage = ref('')
const error = ref('')
const loading = ref(true)
const busy = ref(false)
let rowKey = 1

const selectedCase = computed(
  () => cases.value.find((item) => item.case_id === selectedCaseId.value) || null,
)
const firstError = computed(() => diagnosis.value?.first_error || null)
const hint = computed(() => diagnosis.value?.hint || null)
const diagnosisStatus = computed(() => diagnosis.value?.diagnosis_status || '')
const currentStepText = computed(
  () => {
    const seq = k.value || firstError.value?.k
    return (
      [...lockedSteps.value, ...editableSteps.value].find(
        (step) => step.seq === seq,
      )?.content ||
      steps.value.find((step) => step.seq === seq)?.content ||
      ''
    )
  },
)
const invalidSteps = computed(
  () =>
    !steps.value.length ||
    steps.value.some((step) => !String(step.content || '').trim()),
)
const invalidEditable = computed(
  () =>
    !editableSteps.value.length ||
    editableSteps.value.some((step) => !String(step.content || '').trim()),
)

function resetFlow() {
  attemptId.value = ''
  steps.value = []
  diagnosis.value = null
  k.value = 0
  lockedSteps.value = []
  editableSteps.value = []
  retryResult.value = ''
  retryEvidence.value = ''
  variant.value = null
  variantMessage.value = ''
  error.value = ''
}

async function loadCases() {
  loading.value = true
  try {
    const list = await getCases()
    cases.value = Array.isArray(list) ? list : []
    if (cases.value.length) {
      selectedCaseId.value = cases.value[0].case_id
    }
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function splitAttempt() {
  if (!rawInput.value.trim() || !selectedCaseId.value || busy.value) {
    error.value = '请先选择题目并输入推导文本。'
    return
  }
  busy.value = true
  error.value = ''
  try {
    const created = await createAttempt(rawInput.value, selectedCaseId.value)
    attemptId.value = created.attempt.attempt_id
    steps.value = created.steps.map((step, index) => ({
      _key: `workbench-${rowKey++}`,
      seq: index + 1,
      content: step.content,
    }))
    rememberAttemptId(attemptId.value)
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

async function confirmAndDiagnose() {
  if (!attemptId.value || invalidSteps.value || busy.value) {
    error.value = '步骤链不能为空，且每一步都必须有内容。'
    return
  }
  busy.value = true
  error.value = ''
  try {
    await saveSteps(
      attemptId.value,
      steps.value.map((step, index) => ({
        seq: index + 1,
        content: String(step.content).trim(),
      })),
    )
    diagnosis.value = await diagnose(attemptId.value)
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

function splitForRewrite() {
  const errorK = firstError.value?.k
  if (!errorK) {
    return
  }
  k.value = errorK
  lockedSteps.value = steps.value.slice(0, errorK - 1).map((step, index) => ({
    ...step,
    seq: index + 1,
  }))
  editableSteps.value = steps.value.slice(errorK - 1).map((step, index) => ({
    ...step,
    _key: step._key || `workbench-${rowKey++}`,
    seq: errorK + index,
    content: String(step.content || ''),
  }))
  retryResult.value = ''
  retryEvidence.value = ''
  error.value = ''
}

async function submitRewrite() {
  if (invalidEditable.value || busy.value) {
    error.value = '请补全可改步骤后再提交。'
    return
  }
  busy.value = true
  error.value = ''
  const submitted = [...lockedSteps.value, ...editableSteps.value]
    .sort((left, right) => left.seq - right.seq)
    .map((step, index) => ({
      seq: index + 1,
      content: String(step.content).trim(),
    }))
  try {
    const response = await retry(attemptId.value, submitted)
    attemptId.value = response.attempt.attempt_id
    retryResult.value = response.result
    retryEvidence.value = response.first_error?.evidence || ''
    diagnosis.value = {
      ...(diagnosis.value || {}),
      first_error: response.first_error || null,
      hint: response.hint || null,
    }
    if (response.result === 'incorrect' && response.first_error?.k) {
      k.value = response.first_error.k
      lockedSteps.value = submitted
        .slice(0, response.first_error.k - 1)
        .map((step, index) => ({ ...step, seq: index + 1 }))
      editableSteps.value = submitted
        .slice(response.first_error.k - 1)
        .map((step, index) => ({
          ...step,
          _key: `workbench-${rowKey++}`,
          seq: response.first_error.k + index,
        }))
    }
    rememberAttemptId(attemptId.value)
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

async function allocateVariant() {
  if (busy.value) {
    return
  }
  busy.value = true
  error.value = ''
  try {
    const response = await assignVariant(attemptId.value)
    variant.value = response.variant
    variantMessage.value = response.message || ''
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

onMounted(loadCases)
</script>

<template>
  <section class="workbench-page">
    <div class="card">
      <p class="eyebrow">真实接口 · 单页五步工作台</p>
      <h2>贴题、定位、提示、重写与变式</h2>
      <p class="muted">
        该页面复用现有 API、对象与状态机，不新增字段或模型参数。
      </p>
      <p v-if="loading" class="muted">正在加载题目…</p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </div>

    <div class="card workbench-step">
      <p class="eyebrow">第 1 步 · 贴题校对</p>
      <h3>选择题目并确认步骤</h3>
      <label class="field">
        <span>题目</span>
        <select v-model="selectedCaseId" :disabled="Boolean(attemptId)" @change="resetFlow">
          <option v-for="item in cases" :key="item.case_id" :value="item.case_id">
            {{ item.case_id }} · {{ item.title }} · {{ item.difficulty }}
          </option>
        </select>
      </label>
      <div v-if="selectedCase" class="metric">
        <span class="muted">题干</span>
        <strong><MathText :text="selectedCase.stem" /></strong>
      </div>
      <template v-if="!attemptId">
        <label class="field">
          <span>推导文本（一行一步）</span>
          <textarea v-model="rawInput" rows="8" placeholder="一行一个步骤"></textarea>
        </label>
        <div class="actions">
          <button type="button" :disabled="busy" @click="splitAttempt">
            {{ busy ? '正在切分…' : '切分步骤' }}
          </button>
        </div>
      </template>
      <template v-else>
        <StepEditor :steps="steps" @update:steps="steps = $event" />
        <p v-if="invalidSteps" class="error">步骤链不能为空或包含空行。</p>
        <div class="actions">
          <button type="button" :disabled="busy || invalidSteps" @click="confirmAndDiagnose">
            {{ busy ? '正在定位…' : '确认步骤并定位首错' }}
          </button>
        </div>
      </template>
    </div>

    <div v-if="diagnosis" class="card workbench-step workbench-diagnosis">
      <p class="eyebrow">第 2 步 · 定位首错</p>
      <template v-if="firstError">
        <h3>从第 {{ firstError.k }} 步开始错</h3>
        <p><strong>类型：</strong>{{ firstError.error_type }}</p>
        <p><strong>证据：</strong><MathText :text="firstError.evidence" /></p>
      </template>
      <template v-else-if="diagnosisStatus === 'no_error'">
        <h3>未发现错误</h3>
        <p class="muted">步骤链与参考文本一致。</p>
      </template>
      <template v-else>
        <h3>自动定位把握不足</h3>
        <p class="muted">请返回校对页手动检查步骤文本。</p>
      </template>
    </div>

    <div v-if="firstError && hint" class="workbench-step">
      <p class="eyebrow">第 3 步 · 最小提示</p>
      <HintCard :hint="hint" :step-text="currentStepText" />
      <div class="actions">
        <button type="button" @click="splitForRewrite">开始重写第 {{ firstError.k }} 步</button>
      </div>
    </div>

    <div v-if="k" class="card workbench-step">
      <p class="eyebrow">第 4 步 · 重写验证</p>
      <h3>重写第 {{ k }} 步及之后</h3>
      <div v-if="lockedSteps.length" class="metric">
        <span class="badge">已锁定</span>
        <StepChain :steps="lockedSteps" />
      </div>
      <StepEditor
        :steps="editableSteps"
        :start-seq="k"
        @update:steps="editableSteps = $event"
      />
      <p v-if="invalidEditable" class="error">可改步骤不能包含空行。</p>
      <div class="actions">
        <button type="button" :disabled="busy || invalidEditable" @click="submitRewrite">
          {{ busy ? '正在验证…' : '提交重写' }}
        </button>
      </div>
      <p v-if="retryResult" class="notice">重写结果：{{ retryResult }}</p>
      <p v-if="retryEvidence"><MathText :text="retryEvidence" /></p>
    </div>

    <div v-if="retryResult === 'correct'" class="card workbench-step">
      <p class="eyebrow">第 5 步 · 变式沉淀</p>
      <button type="button" :disabled="busy" @click="allocateVariant">
        {{ busy ? '正在匹配…' : '分配变式' }}
      </button>
      <p v-if="variantMessage" class="notice">{{ variantMessage }}</p>
      <div v-if="variant" class="variant-card">
        <h3>{{ variant.case_id }} · <MathText :text="variant.title" /></h3>
        <p><MathText :text="variant.stem" /></p>
        <router-link :to="{ path: '/capture', query: { case: variant.case_id } }">
          进入变式采集
        </router-link>
      </div>
    </div>
  </section>
</template>
