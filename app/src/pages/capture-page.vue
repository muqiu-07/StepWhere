<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  createAttempt,
  createCustomCase,
  getCases,
  rememberAttemptId,
} from '../api-client.js'
import ImagePicker from '../components/image-picker.vue'
import MathText from '../components/math-text.vue'

const router = useRouter()
const route = useRoute()
const cases = ref([])
const selectedCaseId = ref('')
const rawInput = ref('')
const loading = ref(true)
const submitting = ref(false)
const error = ref('')
const customTitle = ref('')
const customStem = ref('')
const customReferenceSteps = ref('')
const customSubject = ref('calculus')
const customDifficulty = ref('medium')
const customSubmitting = ref(false)
const customError = ref('')
const customNotice = ref('')

const selectedCase = computed(() =>
  cases.value.find((item) => item.case_id === selectedCaseId.value),
)
const canSubmit = computed(
  () =>
    Boolean(selectedCaseId.value) &&
    Boolean(rawInput.value.trim()) &&
    !submitting.value,
)
const selectedIsCustom = computed(() => isCustomCase(selectedCaseId.value))

function isCustomCase(caseId) {
  const match = /^case_([0-9]+)$/.exec(String(caseId || ''))
  return Boolean(match && Number(match[1]) >= 1000)
}

async function loadCases() {
  loading.value = true
  error.value = ''
  try {
    const list = await getCases()
    if (!Array.isArray(list)) {
      throw new Error('题目列表格式异常，无法加载题目。')
    }
    cases.value = list
    if (cases.value.length) {
      const requested = String(route.query.case || '')
      selectedCaseId.value = cases.value.some((item) => item.case_id === requested)
        ? requested
        : cases.value[0].case_id
    }
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!canSubmit.value) {
    return
  }
  submitting.value = true
  error.value = ''
  try {
    const created = await createAttempt(rawInput.value, selectedCaseId.value)
    const attemptId = created.attempt.attempt_id
    rememberAttemptId(attemptId)
    await router.push({ path: '/review', query: { attempt: attemptId } })
  } catch (err) {
    error.value = err.message
  } finally {
    submitting.value = false
  }
}

async function submitCustomCase() {
  customError.value = ''
  customNotice.value = ''
  const referenceSteps = customReferenceSteps.value
    .split(/\r?\n/)
    .map((step) => step.trim())
    .filter(Boolean)
  if (!customStem.value.trim()) {
    customError.value = '请填写题干。'
    return
  }
  if (!referenceSteps.length) {
    customError.value = '请至少填写一行参考步骤。'
    return
  }
  customSubmitting.value = true
  try {
    const payload = {
      stem: customStem.value.trim(),
      reference_steps: referenceSteps,
      subject: customSubject.value,
      difficulty: customDifficulty.value,
    }
    const title = customTitle.value.trim()
    if (title) {
      payload.title = title
    }
    const created = await createCustomCase(payload)
    const list = await getCases()
    if (!Array.isArray(list)) {
      throw new Error('题目列表格式异常，无法刷新自建题。')
    }
    cases.value = list
    selectedCaseId.value = created.case.case_id
    customNotice.value = `已创建 ${created.case.case_id}，开始贴入你的步骤`
    customTitle.value = ''
    customStem.value = ''
    customReferenceSteps.value = ''
  } catch (err) {
    customError.value = err.message
  } finally {
    customSubmitting.value = false
  }
}

onMounted(loadCases)
</script>

<template>
  <section class="card">
    <p class="eyebrow">第 1 步 · 采集</p>
    <h2>选择题目并输入推导</h2>
    <p class="practice-entry-link">
      <router-link to="/practice">离线演练</router-link>
      <span> · </span>
      <router-link to="/workbench">五步工作台</router-link>
    </p>

    <p v-if="loading" class="muted">正在加载题目…</p>

    <details class="custom-case-panel">
      <summary>自建题（贴入参考步骤）</summary>
      <form class="stack custom-case-form" @submit.prevent="submitCustomCase">
        <label class="field">
          <span>标题（可选）</span>
          <input
            v-model="customTitle"
            type="text"
            maxlength="120"
            placeholder="不填则默认使用「自建题」"
          />
        </label>
        <label class="field">
          <span>题干（必填）</span>
          <textarea
            v-model="customStem"
            rows="3"
            maxlength="4000"
            placeholder="输入题目或完整条件"
          ></textarea>
        </label>
        <label class="field">
          <span>参考步骤（必填，一行一步）</span>
          <textarea
            v-model="customReferenceSteps"
            rows="6"
            placeholder="一行一个参考步骤"
          ></textarea>
        </label>
        <div class="custom-case-options">
          <label class="field">
            <span>学科（可选）</span>
            <select v-model="customSubject">
              <option value="calculus">微积分</option>
              <option value="linear_algebra">线性代数</option>
              <option value="probability">概率论</option>
              <option value="other">其他</option>
            </select>
          </label>
          <label class="field">
            <span>难度（可选）</span>
            <select v-model="customDifficulty">
              <option value="easy">简单</option>
              <option value="medium">中等</option>
              <option value="hard">困难</option>
            </select>
          </label>
        </div>
        <p class="muted custom-case-help">
          参考步骤只用于与你的推导逐步对照，不需要写解题提示或评分。
        </p>
        <p v-if="customError" class="error inline-error" role="alert">
          {{ customError }}
        </p>
        <div class="actions">
          <button type="submit" :disabled="customSubmitting">
            {{ customSubmitting ? '正在创建…' : '创建自建题' }}
          </button>
        </div>
      </form>
    </details>

    <p v-if="customNotice" class="notice custom-case-notice" role="status">
      {{ customNotice }}
    </p>
    <p v-if="!loading && !cases.length" class="error">当前没有可用题目。</p>

    <div v-if="cases.length" class="stack">
      <label class="field">
        <span>题目</span>
        <select v-model="selectedCaseId">
          <option v-for="item in cases" :key="item.case_id" :value="item.case_id">
            {{ isCustomCase(item.case_id) ? '自建 · ' : '' }}{{ item.case_id }} ·
            {{ item.title }} · {{ item.difficulty }}
          </option>
        </select>
      </label>
      <p v-if="selectedIsCustom" class="notice custom-case-warning">
        自建题建议在在线模型模式下诊断；离线本地规则只按字面/数值对齐，可能不准。
      </p>
      <div v-if="selectedCase" class="metric">
        <span class="muted">题干</span>
        <strong><MathText :text="selectedCase.stem" /></strong>
      </div>
      <ImagePicker />
      <label class="field">
        <span>手写推导文本</span>
        <textarea
          v-model="rawInput"
          rows="10"
          placeholder="一行一个步骤"
        ></textarea>
      </label>
    </div>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <div class="actions">
      <button type="button" :disabled="!canSubmit" @click="submit">
        {{ submitting ? '正在切分…' : '切分并校对' }}
      </button>
    </div>
  </section>
</template>
