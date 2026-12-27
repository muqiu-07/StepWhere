<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import {
  createAttempt,
  diagnose,
  getCase,
  retry,
  saveSteps,
} from '../api-client.js'
import HintCard from '../components/hint-card.vue'
import MathText from '../components/math-text.vue'
import StepChain from '../components/step-chain.vue'
import StepEditor from '../components/step-editor.vue'

const STORAGE_KEY = 'stepwhere_practice_v1'
const PRACTICE_NOTICE = '离线演练 · 练习数据仅存本机，不计入评测'
const TOPIC_LABELS = {
  limit: '极限',
  derivative: '导数',
  integral: '积分',
  series: '级数',
}
const PRACTICE_KEYS = [
  'case_id',
  'topic',
  'title',
  'stem',
  'sample_input',
  'reference_steps',
]

const practiceModules = import.meta.glob('../fixtures/practice-cases.json', {
  eager: true,
  import: 'default',
})
const route = useRoute()

function isValidPracticeCase(item) {
  if (!item || typeof item !== 'object' || Array.isArray(item)) {
    return false
  }
  const keys = Object.keys(item).sort()
  const expectedKeys = [...PRACTICE_KEYS].sort()
  return (
    keys.length === expectedKeys.length &&
    keys.every((key, index) => key === expectedKeys[index]) &&
    /^case_9(?:0[1-9]|10)$/.test(item.case_id) &&
    Object.prototype.hasOwnProperty.call(TOPIC_LABELS, item.topic) &&
    typeof item.title === 'string' &&
    typeof item.stem === 'string' &&
    typeof item.sample_input === 'string' &&
    Array.isArray(item.reference_steps) &&
    item.reference_steps.every(
      (step) => typeof step === 'string' && step.trim(),
    )
  )
}

const importedPractice = practiceModules['../fixtures/practice-cases.json']
const cases = Array.isArray(importedPractice?.cases)
  ? importedPractice.cases
      .filter((item) => {
        if (!isValidPracticeCase(item)) {
          return false
        }
        return true
      })
      .sort((left, right) => left.case_id.localeCompare(right.case_id))
  : []
const libraryMissing = cases.length === 0

const progress = ref({ version: 1, activeCaseId: '', records: {} })
const activeCaseId = ref('')
const backendChecking = ref(true)
const backendReady = ref(false)
const backendError = ref('')
const busy = ref(false)
const error = ref('')
const stage = ref('prepare')
const rawText = ref('')
const attemptId = ref('')
const steps = ref([])
const guessedK = ref(null)
const guessSkipped = ref(false)
const diagnosisStatus = ref('')
const diagnosisFirstError = ref(null)
const diagnosisHint = ref(null)
const retryResult = ref('')
const retryEvidence = ref('')
const retryFirstError = ref(null)
const retryHint = ref(null)
const retryK = ref(0)
const lockedSteps = ref([])
const editableSteps = ref([])
const foreignMode = ref(false)
const referenceRevealed = ref(false)
let rowKey = 1
let timer = null

const currentCase = computed(
  () => cases.find((item) => item.case_id === activeCaseId.value) || null,
)
const currentRecord = computed(
  () => progress.value.records?.[activeCaseId.value] || null,
)
const stepCount = computed(() => steps.value.length)
const invalidSteps = computed(
  () =>
    !steps.value.length ||
    steps.value.some((step) => !String(step.content || '').trim()),
)
const invalidRetrySteps = computed(
  () =>
    !editableSteps.value.length ||
    editableSteps.value.some((step) => !String(step.content || '').trim()),
)
const practicedCount = computed(
  () => Object.keys(progress.value.records || {}).length,
)
const guessCorrectCount = computed(
  () =>
    Object.values(progress.value.records || {}).filter(
      (record) => record.guessOutcome === 'hit',
    ).length,
)
const rewriteCorrectCount = computed(
  () =>
    Object.values(progress.value.records || {}).filter(
      (record) => record.retryResult === 'correct',
    ).length,
)
const progressPercent = computed(() =>
  Math.round((practicedCount.value / Math.max(cases.length, 1)) * 100),
)
const referenceStepRows = computed(
  () =>
    currentCase.value?.reference_steps?.map((content, index) => ({
      seq: index + 1,
      content,
    })) || [],
)
const diagnosisStepText = computed(() => {
  const k = diagnosisFirstError.value?.k
  return steps.value.find((step) => step.seq === k)?.content || ''
})
const retryStepText = computed(() => {
  const k = retryFirstError.value?.k || retryK.value
  return (
    [...lockedSteps.value, ...editableSteps.value].find(
      (step) => step.seq === k,
    )?.content || ''
  )
})
const guessDisplay = computed(() =>
  guessedK.value ? `第 ${guessedK.value} 步` : '已跳过',
)
const systemDisplay = computed(() => {
  if (diagnosisFirstError.value) {
    return `第 ${diagnosisFirstError.value.k} 步`
  }
  if (diagnosisStatus.value === 'no_error') {
    return '系统未发现错误'
  }
  if (diagnosisStatus.value === 'manual_review') {
    return '自动定位把握不足'
  }
  return '—'
})
const guessOutcomeText = computed(() => {
  if (diagnosisStatus.value === 'no_error') {
    return '系统未发现错误'
  }
  if (diagnosisStatus.value === 'manual_review') {
    return '系统未能自动定位'
  }
  if (!guessedK.value) {
    return '未猜'
  }
  return diagnosisFirstError.value?.k === guessedK.value
    ? '猜中'
    : '未猜中'
})
const stageLabel = computed(() => {
  if (stage.value === 'diagnosis') {
    return '第 2 步 · 看诊断'
  }
  if (stage.value === 'retry') {
    return '第 3 步 · 重写'
  }
  if (stage.value === 'compare') {
    return '第 4 步 · 对照自评'
  }
  return '第 1 步 · 看题与切分'
})
const topicSummaries = computed(() =>
  Object.entries(TOPIC_LABELS).map(([topic, label]) => {
    const topicCases = cases.filter((item) => item.topic === topic)
    const practiced = topicCases.filter(
      (item) => progress.value.records?.[item.case_id],
    )
    return {
      topic,
      label,
      practiced: practiced.length,
      total: topicCases.length,
      elapsedMs: practiced.reduce(
        (sum, item) =>
          sum + Number(progress.value.records[item.case_id].elapsedMs || 0),
        0,
      ),
    }
  }),
)
const totalElapsed = computed(() =>
  Object.values(progress.value.records || {}).reduce(
    (sum, record) => sum + Number(record.elapsedMs || 0),
    0,
  ),
)
const longestCase = computed(() => {
  const entries = cases
    .map((item) => ({
      case: item,
      elapsedMs: Number(progress.value.records?.[item.case_id]?.elapsedMs || 0),
    }))
    .filter((item) => item.elapsedMs > 0)
  return entries.sort((left, right) => right.elapsedMs - left.elapsedMs)[0] || null
})

function emptyProgress() {
  return { version: 1, activeCaseId: '', records: {} }
}

function loadProgress() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) {
      return
    }
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return
    }
    const records = {}
    for (const item of cases) {
      const stored = parsed.records?.[item.case_id]
      if (!stored || typeof stored !== 'object' || Array.isArray(stored)) {
        continue
      }
      records[item.case_id] = {
        startedAt: String(stored.startedAt || new Date().toISOString()),
        elapsedMs: Math.max(0, Number(stored.elapsedMs) || 0),
        guessedK: Number.isInteger(stored.guessedK) ? stored.guessedK : null,
        systemK: Number.isInteger(stored.systemK) ? stored.systemK : null,
        guessOutcome: String(stored.guessOutcome || ''),
        retryResult: String(stored.retryResult || ''),
        selfAssessment: String(stored.selfAssessment || ''),
        completedAt: stored.completedAt ? String(stored.completedAt) : '',
      }
    }
    progress.value = {
      version: 1,
      activeCaseId: String(parsed.activeCaseId || ''),
      records,
    }
  } catch {
    progress.value = emptyProgress()
  }
}

function saveProgress() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(progress.value))
  } catch {
    // Practice remains usable in memory when localStorage is unavailable.
  }
}

function ensureRecord(caseId) {
  if (!progress.value.records[caseId]) {
    progress.value.records[caseId] = {
      startedAt: new Date().toISOString(),
      elapsedMs: 0,
      guessedK: null,
      systemK: null,
      guessOutcome: '',
      retryResult: '',
      selfAssessment: '',
      completedAt: '',
    }
  }
  return progress.value.records[caseId]
}

function toEditorRows(values) {
  return values.map((step, index) => ({
    _key: `practice-step-${rowKey++}`,
    seq: index + 1,
    content: String(step.content || ''),
  }))
}

function resetQuestion(caseId) {
  error.value = ''
  stage.value = 'prepare'
  rawText.value = ''
  attemptId.value = ''
  steps.value = []
  guessedK.value = null
  guessSkipped.value = false
  diagnosisStatus.value = ''
  diagnosisFirstError.value = null
  diagnosisHint.value = null
  retryResult.value = ''
  retryEvidence.value = ''
  retryFirstError.value = null
  retryHint.value = null
  retryK.value = 0
  lockedSteps.value = []
  editableSteps.value = []
  foreignMode.value = false
  referenceRevealed.value = false
  activeCaseId.value = caseId
  progress.value.activeCaseId = caseId
  saveProgress()
}

function selectCase(caseId) {
  if (busy.value || caseId === activeCaseId.value) {
    return
  }
  resetQuestion(caseId)
}

function fillSample() {
  if (!currentCase.value) {
    return
  }
  rawText.value = currentCase.value.sample_input
  error.value = ''
}

async function createAndSplit() {
  if (!currentCase.value || !rawText.value.trim() || busy.value) {
    error.value = '请先填入示例错例或输入你的步骤。'
    return
  }
  busy.value = true
  error.value = ''
  try {
    const created = await createAttempt(rawText.value, currentCase.value.case_id)
    attemptId.value = created.attempt.attempt_id
    steps.value = toEditorRows(created.steps || [])
    ensureRecord(currentCase.value.case_id)
    saveProgress()
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

function chooseGuess(number) {
  guessedK.value = number
  guessSkipped.value = false
  const record = ensureRecord(activeCaseId.value)
  record.guessedK = number
  saveProgress()
}

function skipGuess() {
  guessedK.value = null
  guessSkipped.value = true
  const record = ensureRecord(activeCaseId.value)
  record.guessedK = null
  saveProgress()
}

async function saveAndDiagnose() {
  if (!attemptId.value || invalidSteps.value || busy.value) {
    error.value = '步骤链不能为空，且每一步都必须有内容。'
    return
  }
  busy.value = true
  error.value = ''
  try {
    const payload = steps.value.map((step, index) => ({
      seq: index + 1,
      content: String(step.content).trim(),
    }))
    await saveSteps(attemptId.value, payload)
    const result = await diagnose(attemptId.value)
    diagnosisStatus.value = result.diagnosis_status || ''
    diagnosisFirstError.value = result.first_error || null
    diagnosisHint.value = result.hint || null
    const systemK = result.first_error?.k || null
    let outcome = 'skipped'
    if (diagnosisStatus.value === 'no_error') {
      outcome = 'no_error'
    } else if (diagnosisStatus.value === 'manual_review') {
      outcome = 'manual_review'
    } else if (guessedK.value) {
      outcome = systemK === guessedK.value ? 'hit' : 'miss'
    }
    const record = ensureRecord(activeCaseId.value)
    record.guessedK = guessedK.value
    record.systemK = systemK
    record.guessOutcome = outcome
    saveProgress()
    stage.value = 'diagnosis'
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

function splitForRetry(values, errorK) {
  if (
    !Number.isInteger(errorK) ||
    errorK < 1 ||
    errorK > values.length
  ) {
    throw new Error('系统没有给出可重写的首错位置。')
  }
  retryK.value = errorK
  lockedSteps.value = values.slice(0, errorK - 1).map((step, index) => ({
    ...step,
    seq: index + 1,
  }))
  editableSteps.value = values.slice(errorK - 1).map((step, index) => ({
    ...step,
    _key: step._key || `practice-retry-${rowKey++}`,
    seq: errorK + index,
    content: String(step.content || ''),
  }))
}

function enterRetry() {
  if (!diagnosisFirstError.value?.k) {
    stage.value = 'compare'
    return
  }
  try {
    splitForRetry(steps.value, diagnosisFirstError.value.k)
    retryResult.value = ''
    retryEvidence.value = ''
    retryFirstError.value = diagnosisFirstError.value
    retryHint.value = diagnosisHint.value
    error.value = ''
    stage.value = 'retry'
  } catch (err) {
    error.value = err.message
  }
}

async function submitRetry() {
  if (invalidRetrySteps.value || busy.value) {
    error.value = '请补全第 k 步及之后的步骤，再提交重写。'
    return
  }
  busy.value = true
  error.value = ''
  const submittedSteps = [...lockedSteps.value, ...editableSteps.value]
    .sort((left, right) => left.seq - right.seq)
    .map((step, index) => ({
      seq: index + 1,
      content: String(step.content).trim(),
    }))
  try {
    const response = await retry(attemptId.value, submittedSteps)
    attemptId.value = response.attempt.attempt_id
    retryResult.value = response.result
    retryEvidence.value = response.first_error?.evidence || ''
    retryFirstError.value = response.first_error || null
    retryHint.value = response.hint || null
    if (response.result === 'incorrect' && response.first_error?.k) {
      splitForRetry(submittedSteps, response.first_error.k)
    }
    const record = ensureRecord(activeCaseId.value)
    record.retryResult = response.result
    saveProgress()
  } catch (err) {
    error.value = err.message
  } finally {
    busy.value = false
  }
}

function goCompare() {
  error.value = ''
  stage.value = 'compare'
}

function nextCaseAfterReview() {
  if (!cases.length) {
    return
  }
  const currentIndex = cases.findIndex(
    (item) => item.case_id === activeCaseId.value,
  )
  const ordered = [
    ...cases.slice(currentIndex + 1),
    ...cases.slice(0, currentIndex + 1),
  ]
  const next =
    ordered.find((item) => !progress.value.records?.[item.case_id]?.completedAt) ||
    ordered.find((item) => item.case_id !== activeCaseId.value) ||
    cases[0]
  resetQuestion(next.case_id)
}

function assess(value) {
  const record = ensureRecord(activeCaseId.value)
  record.selfAssessment = value
  record.completedAt = new Date().toISOString()
  saveProgress()
  nextCaseAfterReview()
}

function drawRandomCase() {
  if (!cases.length) {
    return
  }
  const candidates = cases.filter((item) => item.case_id !== activeCaseId.value)
  const pool = candidates.length ? candidates : cases
  resetQuestion(pool[Math.floor(Math.random() * pool.length)].case_id)
}

function retryUnfinished() {
  const candidates = cases.filter((item) => {
    const record = progress.value.records?.[item.case_id]
    return (
      !record ||
      (record.retryResult !== 'correct' && record.selfAssessment !== 'correct')
    )
  })
  if (!candidates.length) {
    error.value = '10 道题都已改对，可点击“随机抽一题”继续练习。'
    return
  }
  resetQuestion(
    candidates[Math.floor(Math.random() * candidates.length)].case_id,
  )
}

function clearPractice() {
  progress.value = emptyProgress()
  try {
    localStorage.removeItem(STORAGE_KEY)
  } catch {
    // Ignore storage failures; in-memory progress was still reset.
  }
  resetQuestion(cases[0]?.case_id || '')
}

function caseStatusLabel(caseId) {
  const record = progress.value.records?.[caseId]
  if (!record) {
    return '未练'
  }
  if (record.selfAssessment === 'correct') {
    return '改对了'
  }
  if (record.selfAssessment === 'almost') {
    return '还差点'
  }
  if (record.selfAssessment === 'missed') {
    return '没改对'
  }
  if (record.selfAssessment === 'skipped') {
    return '已跳过自评'
  }
  if (record.completedAt) {
    return '已完成'
  }
  return '进行中'
}

function formatDuration(milliseconds) {
  const seconds = Math.max(0, Math.round(Number(milliseconds || 0) / 1000))
  if (seconds < 60) {
    return `${seconds} 秒`
  }
  return `${Math.floor(seconds / 60)} 分 ${seconds % 60} 秒`
}

function exportPayload() {
  return {
    notice: PRACTICE_NOTICE,
    exported_at: new Date().toISOString(),
    totals: {
      practiced: practicedCount.value,
      guess_correct: guessCorrectCount.value,
      rewrite_correct: rewriteCorrectCount.value,
      elapsed_ms: totalElapsed.value,
      longest_case_id: longestCase.value?.case.case_id || null,
    },
    topics: topicSummaries.value.map((item) => ({
      topic: item.topic,
      practiced: item.practiced,
      total: item.total,
      elapsed_ms: item.elapsedMs,
    })),
    cases: cases.map((item) => {
      const record = progress.value.records?.[item.case_id]
      return {
        case_id: item.case_id,
        title: item.title,
        topic: item.topic,
        practiced: Boolean(record),
        elapsed_ms: Number(record?.elapsedMs || 0),
        guessed_k: record?.guessedK ?? null,
        system_k: record?.systemK ?? null,
        guess_outcome: record?.guessOutcome || '',
        retry_result: record?.retryResult || '',
        self_assessment: record?.selfAssessment || '',
      }
    }),
  }
}

function markdownReport() {
  const payload = exportPayload()
  const lines = [
    '# StepWhere 离线演练记录',
    '',
    `> ${PRACTICE_NOTICE}`,
    '',
    `- 已练：${payload.totals.practiced}/${cases.length}`,
    `- 猜中：${payload.totals.guess_correct}`,
    `- 重写验证正确：${payload.totals.rewrite_correct}`,
    `- 总用时：${formatDuration(payload.totals.elapsed_ms)}`,
    `- 卡最久：${longestCase.value ? `${longestCase.value.case.title}（${formatDuration(longestCase.value.elapsedMs)}）` : '暂无'}`,
    '',
    '## 题型分布',
    '',
    '| 题型 | 已练 | 总题数 | 用时 |',
    '|---|---:|---:|---:|',
    ...payload.topics.map(
      (item) =>
        `| ${TOPIC_LABELS[item.topic]} | ${item.practiced} | ${item.total} | ${formatDuration(item.elapsed_ms)} |`,
    ),
    '',
    '## 逐题记录',
    '',
    '| case_id | 标题 | 状态 | 用时 | 猜测结果 | 重写结果 | 自评 |',
    '|---|---|---|---:|---|---|---|',
    ...payload.cases.map((item) => {
      const record = progress.value.records?.[item.case_id]
      return `| ${item.case_id} | ${item.title} | ${record ? caseStatusLabel(item.case_id) : '未练'} | ${formatDuration(item.elapsed_ms)} | ${record?.guessOutcome || '—'} | ${item.retry_result || '—'} | ${item.self_assessment || '—'} |`
    }),
    '',
  ]
  return lines.join('\n')
}

function downloadText(content, filename, mediaType) {
  const blob = new Blob([content], { type: mediaType })
  const objectUrl = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = objectUrl
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  setTimeout(() => URL.revokeObjectURL(objectUrl), 500)
}

function dateStamp() {
  return new Date().toISOString().slice(0, 10)
}

function downloadMarkdown() {
  downloadText(
    markdownReport(),
    `stepwhere-practice-${dateStamp()}.md`,
    'text/markdown;charset=utf-8',
  )
}

function downloadJson() {
  downloadText(
    JSON.stringify(exportPayload(), null, 2),
    `stepwhere-practice-${dateStamp()}.json`,
    'application/json;charset=utf-8',
  )
}

async function verifyPracticeBackend() {
  if (libraryMissing) {
    backendChecking.value = false
    return
  }
  backendChecking.value = true
  backendError.value = ''
  try {
    await getCase('case_901')
    backendReady.value = true
  } catch (err) {
    backendReady.value = false
    backendError.value =
      err.status === 404
        ? '当前后端未加载离线演练题库，请用离线启动器启动'
        : err.message
  } finally {
    backendChecking.value = false
  }
}

onMounted(() => {
  loadProgress()
  const storedActive = progress.value.activeCaseId
  const requested = String(route.query.case || '')
  const requestedCase = cases.find((item) => item.case_id === requested)?.case_id
  const initial =
    requestedCase ||
    cases.find((item) => item.case_id === storedActive)?.case_id ||
    cases[0]?.case_id ||
    ''
  if (initial) {
    resetQuestion(initial)
  }
  timer = setInterval(() => {
    const record = progress.value.records?.[activeCaseId.value]
    if (record) {
      record.elapsedMs = Number(record.elapsedMs || 0) + 1000
      saveProgress()
    }
  }, 1000)
  void verifyPracticeBackend()
})

onBeforeUnmount(() => {
  if (timer !== null) {
    clearInterval(timer)
  }
  saveProgress()
})
</script>

<template>
  <section class="practice-page">
    <div class="card practice-overview">
      <div class="practice-overview-heading">
        <div>
          <p class="eyebrow">离线演练 · 10 道本地题</p>
          <h2>按四步练习首错诊断</h2>
          <p class="practice-privacy">{{ PRACTICE_NOTICE }}</p>
        </div>
        <div
          class="practice-ring"
          :style="{ '--practice-progress': progressPercent }"
          :aria-label="`已练 ${practicedCount}/${cases.length}`"
        >
          <strong>{{ practicedCount }}/{{ cases.length }}</strong>
        </div>
      </div>

      <p v-if="libraryMissing" class="error" role="alert">
        未找到演练题库
      </p>
      <template v-else>
        <div class="practice-stats">
          <div class="metric">
            <span class="muted">已练</span>
            <strong>{{ practicedCount }}/{{ cases.length }}</strong>
          </div>
          <div class="metric">
            <span class="muted">猜中</span>
            <strong>{{ guessCorrectCount }}</strong>
          </div>
          <div class="metric">
            <span class="muted">验证通过</span>
            <strong>{{ rewriteCorrectCount }}</strong>
          </div>
          <div class="metric">
            <span class="muted">总用时</span>
            <strong>{{ formatDuration(totalElapsed) }}</strong>
          </div>
        </div>

        <div class="practice-case-grid" aria-label="演练题列表">
          <button
            v-for="item in cases"
            :key="item.case_id"
            type="button"
            class="practice-case-button"
            :class="{ active: item.case_id === activeCaseId }"
            :aria-pressed="item.case_id === activeCaseId"
            @click="selectCase(item.case_id)"
          >
            <strong>{{ item.case_id.replace('case_', '') }}</strong>
            <span>{{ item.title }}</span>
            <small>{{ TOPIC_LABELS[item.topic] }} · {{ caseStatusLabel(item.case_id) }}</small>
          </button>
        </div>

        <div class="actions practice-overview-actions">
          <button type="button" class="secondary" @click="drawRandomCase">
            随机抽一题
          </button>
          <button type="button" class="secondary" @click="retryUnfinished">
            重练未改对/未练
          </button>
          <button type="button" class="danger" @click="clearPractice">
            清空重练
          </button>
        </div>
      </template>
    </div>

    <div v-if="backendChecking" class="card">
      <p class="muted">正在检查离线演练题库…</p>
    </div>
    <div v-else-if="backendError" class="card">
      <p class="error" role="alert">{{ backendError }}</p>
    </div>

    <template v-else-if="backendReady && currentCase">
      <div class="card practice-question">
        <p class="eyebrow">{{ stageLabel }} · {{ currentCase.case_id }}</p>
        <h2><MathText :text="currentCase.title" /></h2>
        <p><MathText :text="currentCase.stem" /></p>
        <p v-if="error" class="error inline-error" role="alert">{{ error }}</p>

        <template v-if="stage === 'prepare'">
          <template v-if="!attemptId">
            <div class="actions">
              <button type="button" class="secondary" @click="fillSample">
                填入示例错例
              </button>
            </div>
            <label class="field">
              <span>你的推导文本（一行一步）</span>
              <textarea
                v-model="rawText"
                rows="9"
                placeholder="填入示例错例，或直接粘贴自己的步骤"
              ></textarea>
            </label>
            <div class="actions">
              <button type="button" :disabled="busy" @click="createAndSplit">
                {{ busy ? '正在切分…' : '切分步骤' }}
              </button>
            </div>
          </template>

          <template v-else>
            <h3>确认切分步骤</h3>
            <StepEditor
              :steps="steps"
              @update:steps="steps = $event"
            />
            <p v-if="invalidSteps" class="error">
              步骤链不能为空，且每一步都必须有内容。
            </p>

            <div class="practice-guess">
              <h3>你猜首错在第几步？</h3>
              <div class="practice-guess-chips">
                <button
                  v-for="number in stepCount"
                  :key="number"
                  type="button"
                  class="secondary"
                  :class="{ active: guessedK === number }"
                  :aria-pressed="guessedK === number"
                  @click="chooseGuess(number)"
                >
                  {{ number }}
                </button>
                <button type="button" class="secondary" @click="skipGuess">
                  跳过猜测
                </button>
              </div>
              <p class="muted">
                {{ guessSkipped ? '已跳过猜测' : guessedK ? `你猜：第 ${guessedK} 步` : '尚未选择' }}
              </p>
            </div>

            <div class="actions">
              <button
                type="button"
                :disabled="busy || invalidSteps"
                @click="saveAndDiagnose"
              >
                {{ busy ? '正在诊断…' : '查看诊断' }}
              </button>
            </div>
          </template>
        </template>

        <template v-else-if="stage === 'diagnosis'">
          <div class="practice-compare-grid">
            <div class="metric">
              <span class="muted">你猜 k</span>
              <strong>{{ guessDisplay }}</strong>
            </div>
            <div class="metric">
              <span class="muted">系统 k</span>
              <strong>{{ systemDisplay }}</strong>
            </div>
          </div>
          <p class="practice-verdict">{{ guessOutcomeText }}</p>
          <div v-if="diagnosisFirstError" class="practice-evidence">
            <p><strong>首错证据：</strong></p>
            <p><MathText :text="diagnosisFirstError.evidence" /></p>
          </div>
          <HintCard
            v-if="diagnosisFirstError && diagnosisHint"
            :hint="diagnosisHint"
            :step-text="diagnosisStepText"
          />
          <div class="actions">
            <button
              v-if="diagnosisFirstError"
              type="button"
              @click="enterRetry"
            >
              重写第 {{ diagnosisFirstError.k }} 步
            </button>
            <button type="button" class="secondary" @click="goCompare">
              {{ diagnosisFirstError ? '直接对照自评' : '进入对照自评' }}
            </button>
          </div>
        </template>

        <template v-else-if="stage === 'retry'">
          <h3>重写第 {{ retryK || 'k' }} 步</h3>
          <div v-if="lockedSteps.length" class="practice-locked">
            <span class="badge">已锁定</span>
            <p class="muted">第 {{ retryK }} 步之前只读</p>
            <StepChain :steps="lockedSteps" />
          </div>
          <StepEditor
            :steps="editableSteps"
            :start-seq="retryK"
            @update:steps="editableSteps = $event"
          />
          <p v-if="invalidRetrySteps" class="error">
            请补全第 k 步及之后的步骤。
          </p>
          <div class="actions">
            <button
              type="button"
              :disabled="busy || invalidRetrySteps"
              @click="submitRetry"
            >
              {{ busy ? '正在验证…' : '提交重写' }}
            </button>
            <button type="button" class="secondary" @click="goCompare">
              直接对照自评
            </button>
          </div>

          <div
            v-if="retryResult"
            class="practice-retry-result"
            :class="`result-${retryResult}`"
          >
            <h3>
              {{
                retryResult === 'correct'
                  ? '重写验证正确'
                  : retryResult === 'incorrect'
                    ? '仍有错误'
                    : '暂时无法判定'
              }}
            </h3>
            <p v-if="retryEvidence">
              <strong>证据：</strong><MathText :text="retryEvidence" />
            </p>
            <p v-if="retryResult === 'incorrect'" class="muted">
              可继续修改并再次提交，也可以先去对照自评。
            </p>
          </div>
          <HintCard
            v-if="retryResult === 'incorrect' && retryFirstError && retryHint"
            :hint="retryHint"
            :step-text="retryStepText"
          />
          <div v-if="retryResult" class="actions">
            <button type="button" @click="goCompare">进入对照自评</button>
          </div>
        </template>

        <template v-else-if="stage === 'compare'">
          <h3>对照参考并自评</h3>
          <label class="practice-foreign-toggle">
            <input v-model="foreignMode" type="checkbox" />
            <span>给别人练（隐藏参考步骤，避免直接看到答案）</span>
          </label>

          <template v-if="!foreignMode">
            <details class="practice-reference">
              <summary>查看参考步骤（默认折叠）</summary>
              <StepChain :steps="referenceStepRows" />
            </details>
          </template>
          <template v-else>
            <button
              type="button"
              class="secondary"
              @click="referenceRevealed = !referenceRevealed"
            >
              {{ referenceRevealed ? '收起参考' : '揭晓参考' }}
            </button>
            <div v-if="referenceRevealed" class="practice-reference-revealed">
              <StepChain :steps="referenceStepRows" />
            </div>
          </template>

          <div class="practice-assessment">
            <h3>这次改得怎么样？</h3>
            <div class="actions">
              <button type="button" @click="assess('correct')">改对了</button>
              <button type="button" class="secondary" @click="assess('almost')">
                还差点
              </button>
              <button type="button" class="danger" @click="assess('missed')">
                没改对
              </button>
              <button type="button" class="secondary" @click="assess('skipped')">
                跳过自评
              </button>
            </div>
          </div>
        </template>
      </div>
    </template>

    <div v-if="!libraryMissing" class="card practice-summary">
      <div class="pattern-heading">
        <div>
          <p class="eyebrow">收尾汇总</p>
          <h2>本地练习记录</h2>
        </div>
        <div class="actions">
          <button type="button" class="secondary" @click="downloadMarkdown">
            下载 Markdown
          </button>
          <button type="button" class="secondary" @click="downloadJson">
            下载 JSON
          </button>
        </div>
      </div>
      <div class="practice-summary-grid">
        <div
          v-for="item in topicSummaries"
          :key="item.topic"
          class="metric"
        >
          <span class="muted">{{ item.label }}</span>
          <strong>{{ item.practiced }}/{{ item.total }}</strong>
          <small>{{ formatDuration(item.elapsedMs) }}</small>
        </div>
      </div>
      <p>
        <strong>累计用时：</strong>{{ formatDuration(totalElapsed) }}
      </p>
      <p>
        <strong>卡最久：</strong>
        <template v-if="longestCase">
          {{ longestCase.case.title }}（{{ formatDuration(longestCase.elapsedMs) }}）
        </template>
        <template v-else>暂无</template>
      </p>
    </div>
  </section>
</template>
