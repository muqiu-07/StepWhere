<script setup>
import { ref } from 'vue'
import { getLearnerId } from '../api-client.js'

defineProps({
  learnerId: {
    type: String,
    default: '',
  },
})

const emit = defineEmits(['imported'])
const PRACTICE_KEY = 'stepwhere_practice_v1'
const LEARNER_KEY = 'stepwhere_learner_id'
const PROFILE_KEYS = [
  'exported_at',
  'format',
  'learner_id',
  'practice',
]
const PRACTICE_KEYS = ['activeCaseId', 'records', 'version']
const RECORD_KEYS = [
  'completedAt',
  'elapsedMs',
  'guessOutcome',
  'guessedK',
  'retryResult',
  'selfAssessment',
  'startedAt',
  'systemK',
]
const CASE_IDS = Array.from(
  { length: 10 },
  (_, index) => `case_${901 + index}`,
)
const GUESS_OUTCOMES = new Set([
  '',
  'hit',
  'miss',
  'no_error',
  'manual_review',
  'skipped',
])
const RETRY_RESULTS = new Set(['', 'correct', 'incorrect', 'incomplete'])
const SELF_ASSESSMENTS = new Set([
  '',
  'correct',
  'almost',
  'missed',
  'skipped',
])

const importText = ref('')
const error = ref('')
const status = ref('')
const pendingProfile = ref(null)
const pendingCurrentId = ref('')

function isPlainObject(value) {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value)
}

function hasExactKeys(value, expected) {
  const actual = Object.keys(value).sort()
  const wanted = [...expected].sort()
  return (
    actual.length === wanted.length &&
    actual.every((key, index) => key === wanted[index])
  )
}

function emptyPractice() {
  return { version: 1, activeCaseId: '', records: {} }
}

function validatePractice(value) {
  if (!isPlainObject(value) || !hasExactKeys(value, PRACTICE_KEYS)) {
    throw new Error('档案中的 practice 结构不完整。')
  }
  if (value.version !== 1) {
    throw new Error('档案中的练习版本必须为 version=1。')
  }
  if (
    value.activeCaseId !== '' &&
    !/^case_9(?:0[1-9]|10)$/.test(value.activeCaseId)
  ) {
    throw new Error('档案中的 activeCaseId 不合法。')
  }
  if (!isPlainObject(value.records)) {
    throw new Error('档案中的 practice.records 必须是对象。')
  }

  const normalizedRecords = {}
  for (const [caseId, record] of Object.entries(value.records)) {
    if (
      !CASE_IDS.includes(caseId) ||
      !isPlainObject(record) ||
      !hasExactKeys(record, RECORD_KEYS)
    ) {
      throw new Error('档案包含不支持的演练记录或字段。')
    }
    if (
      typeof record.startedAt !== 'string' ||
      typeof record.elapsedMs !== 'number' ||
      !Number.isFinite(record.elapsedMs) ||
      record.elapsedMs < 0 ||
      !(record.guessedK === null ||
        (Number.isInteger(record.guessedK) && record.guessedK > 0)) ||
      !(record.systemK === null ||
        (Number.isInteger(record.systemK) && record.systemK > 0)) ||
      !GUESS_OUTCOMES.has(record.guessOutcome) ||
      !RETRY_RESULTS.has(record.retryResult) ||
      !SELF_ASSESSMENTS.has(record.selfAssessment) ||
      typeof record.completedAt !== 'string'
    ) {
      throw new Error('档案包含不合法的练习记录值。')
    }
    normalizedRecords[caseId] = {
      startedAt: record.startedAt,
      elapsedMs: record.elapsedMs,
      guessedK: record.guessedK,
      systemK: record.systemK,
      guessOutcome: record.guessOutcome,
      retryResult: record.retryResult,
      selfAssessment: record.selfAssessment,
      completedAt: record.completedAt,
    }
  }
  return {
    version: 1,
    activeCaseId: value.activeCaseId,
    records: normalizedRecords,
  }
}

function validateProfile(value) {
  if (!isPlainObject(value) || !hasExactKeys(value, PROFILE_KEYS)) {
    throw new Error('匿名档案顶层结构不正确。')
  }
  if (value.format !== 'stepwhere-profile-v1') {
    throw new Error('匿名档案 format 必须为 stepwhere-profile-v1。')
  }
  if (!/^anon_[0-9a-f]{10}$/.test(value.learner_id)) {
    throw new Error('匿名档案中的 learner_id 不合法。')
  }
  if (
    typeof value.exported_at !== 'string' ||
    !/^\d{4}-\d{2}-\d{2}T/.test(value.exported_at) ||
    Number.isNaN(Date.parse(value.exported_at))
  ) {
    throw new Error('匿名档案中的 exported_at 不是合法 ISO 时间。')
  }
  return {
    format: value.format,
    exported_at: value.exported_at,
    learner_id: value.learner_id,
    practice: validatePractice(value.practice),
  }
}

function dateStamp() {
  const date = new Date()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}${month}${day}`
}

function downloadJson(payload) {
  const blob = new Blob([JSON.stringify(payload, null, 2)], {
    type: 'application/json;charset=utf-8',
  })
  const objectUrl = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = objectUrl
  anchor.download = `stepwhere-profile-${dateStamp()}.json`
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  setTimeout(() => URL.revokeObjectURL(objectUrl), 500)
}

function exportProfile() {
  error.value = ''
  status.value = ''
  try {
    const raw = localStorage.getItem(PRACTICE_KEY)
    const practice =
      raw === null ? emptyPractice() : validatePractice(JSON.parse(raw))
    const learnerId = getLearnerId()
    if (!/^anon_[0-9a-f]{10}$/.test(learnerId)) {
      throw new Error('当前匿名标识不合法，无法导出。')
    }
    downloadJson({
      format: 'stepwhere-profile-v1',
      exported_at: new Date().toISOString(),
      learner_id: learnerId,
      practice,
    })
    status.value = '已导出匿名档案码。'
  } catch (err) {
    error.value =
      err instanceof SyntaxError
        ? '本机练习记录无法解析，不能导出。'
        : err.message
  }
}

function writeProfile(profile) {
  error.value = ''
  status.value = ''
  let oldLearner = null
  let oldPractice = null
  try {
    oldLearner = localStorage.getItem(LEARNER_KEY)
    oldPractice = localStorage.getItem(PRACTICE_KEY)
    localStorage.setItem(LEARNER_KEY, profile.learner_id)
    localStorage.setItem(PRACTICE_KEY, JSON.stringify(profile.practice))
  } catch {
    try {
      if (oldLearner === null) {
        localStorage.removeItem(LEARNER_KEY)
      } else {
        localStorage.setItem(LEARNER_KEY, oldLearner)
      }
      if (oldPractice === null) {
        localStorage.removeItem(PRACTICE_KEY)
      } else {
        localStorage.setItem(PRACTICE_KEY, oldPractice)
      }
    } catch {
      // The original write failure is still reported below.
    }
    error.value = '匿名档案写入本机存储失败，未替换当前记录。'
    return false
  }
  pendingProfile.value = null
  pendingCurrentId.value = ''
  importText.value = ''
  status.value = '已导入匿名档案'
  emit('imported')
  return true
}

function processImportText(text) {
  error.value = ''
  status.value = ''
  pendingProfile.value = null
  pendingCurrentId.value = ''
  let profile
  try {
    profile = validateProfile(JSON.parse(text))
  } catch (err) {
    error.value =
      err instanceof SyntaxError
        ? '粘贴内容不是合法 JSON，未修改本机记录。'
        : `${err.message} 未修改本机记录。`
    return
  }

  const current = getLearnerId()
  if (profile.learner_id === current) {
    writeProfile(profile)
    return
  }
  pendingCurrentId.value = current
  pendingProfile.value = profile
  status.value = '请确认是否替换本机匿名标识与练习记录。'
}

function importPastedProfile() {
  processImportText(importText.value)
}

async function importFile(event) {
  const file = event.target.files?.[0]
  if (!file) {
    return
  }
  try {
    importText.value = await file.text()
    processImportText(importText.value)
  } catch {
    error.value = '无法读取所选文件，未修改本机记录。'
  } finally {
    event.target.value = ''
  }
}

function cancelReplacement() {
  pendingProfile.value = null
  pendingCurrentId.value = ''
  status.value = '已取消导入，本机记录未修改。'
}

function confirmReplacement() {
  if (pendingProfile.value) {
    writeProfile(pendingProfile.value)
  }
}
</script>

<template>
  <section class="card profile-transfer" aria-label="匿名档案码">
    <p class="eyebrow">匿名档案码 · 仅本机 JSON</p>
    <h2>导出或导入匿名档案</h2>
    <p class="muted">
      匿名档案不是账号，不上传、不联网同步，只包含匿名标识与本机演练记录。
    </p>

    <div class="actions">
      <button type="button" @click="exportProfile">导出匿名档案</button>
      <label class="profile-file-button">
        <span>选择 JSON 文件</span>
        <input type="file" accept=".json,application/json" @change="importFile" />
      </label>
    </div>

    <label class="field">
      <span>或粘贴匿名档案 JSON</span>
      <textarea
        v-model="importText"
        rows="7"
        placeholder="粘贴 stepwhere-profile-v1 JSON"
      ></textarea>
    </label>
    <div class="actions">
      <button type="button" @click="importPastedProfile">导入粘贴内容</button>
    </div>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="status" class="notice profile-status" role="status">{{ status }}</p>

    <div v-if="pendingProfile" class="profile-confirmation" role="alertdialog">
      <h3>确认替换本机匿名档案？</h3>
      <p>当前匿名 ID：<strong>{{ pendingCurrentId }}</strong></p>
      <p>文件匿名 ID：<strong>{{ pendingProfile.learner_id }}</strong></p>
      <p class="error">将替换本机匿名标识与练习记录。</p>
      <div class="actions">
        <button type="button" class="danger" @click="confirmReplacement">
          确认替换并导入
        </button>
        <button type="button" class="secondary" @click="cancelReplacement">
          取消
        </button>
      </div>
    </div>
  </section>
</template>
