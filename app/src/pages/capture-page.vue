<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createAttempt, getCases, rememberAttemptId } from '../api-client.js'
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

const selectedCase = computed(() =>
  cases.value.find((item) => item.case_id === selectedCaseId.value),
)
const canSubmit = computed(
  () =>
    Boolean(selectedCaseId.value) &&
    Boolean(rawInput.value.trim()) &&
    !submitting.value,
)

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

onMounted(loadCases)
</script>

<template>
  <section class="card">
    <p class="eyebrow">第 1 步 · 采集</p>
    <h2>选择题目并输入推导</h2>

    <p v-if="loading" class="muted">正在加载题目…</p>
    <p v-else-if="!cases.length" class="error">当前没有可用题目。</p>

    <div v-if="cases.length" class="stack">
      <label class="field">
        <span>题目</span>
        <select v-model="selectedCaseId">
          <option v-for="item in cases" :key="item.case_id" :value="item.case_id">
            {{ item.case_id }} · {{ item.title }} · {{ item.difficulty }}
          </option>
        </select>
      </label>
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
