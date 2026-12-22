<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createAttempt, getCases, rememberAttemptId } from '../api-client.js'

const router = useRouter()
const route = useRoute()
const cases = ref([])
const selectedCaseId = ref('')
const rawInput = ref('')
const loading = ref(true)
const submitting = ref(false)
const error = ref('')
const imageError = ref('')
const previewUrl = ref('')
const previewName = ref('')
const cameraInput = ref(null)
const albumInput = ref(null)
const maxImageBytes = 10 * 1024 * 1024

const selectedCase = computed(() =>
  cases.value.find((item) => item.case_id === selectedCaseId.value),
)
const canSubmit = computed(
  () =>
    Boolean(selectedCaseId.value) &&
    Boolean(rawInput.value.trim()) &&
    !submitting.value,
)

function releasePreview() {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = ''
  }
}

function openImagePicker(kind) {
  const input = kind === 'camera' ? cameraInput.value : albumInput.value
  input?.click()
}

function handleImageChange(event) {
  const input = event.target
  const files = input.files
  imageError.value = ''
  try {
    if (!files || files.length === 0) {
      return
    }
    if (files.length !== 1) {
      imageError.value = '一次只能选择一张图片。'
      return
    }
    const file = files[0]
    if (!file.type.toLowerCase().startsWith('image/')) {
      imageError.value = '仅支持 image/* 图片文件。'
      return
    }
    if (file.size > maxImageBytes) {
      imageError.value = '图片不能超过 10MB。'
      return
    }
    releasePreview()
    previewUrl.value = URL.createObjectURL(file)
    previewName.value = file.name || '已选择图片'
  } catch {
    releasePreview()
    imageError.value = '无法读取图片预览，请重新选择。'
  } finally {
    input.value = ''
  }
}

function removeImage() {
  releasePreview()
  previewName.value = ''
  imageError.value = ''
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

onMounted(loadCases)
onBeforeUnmount(releasePreview)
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
        <strong>{{ selectedCase.stem }}</strong>
      </div>
      <div class="image-entry">
        <div class="field">
          <span>对照图片（可选）</span>
          <div class="image-controls">
            <button
              type="button"
              class="secondary image-picker-button"
              @click="openImagePicker('camera')"
            >
              拍照
            </button>
            <button
              type="button"
              class="secondary image-picker-button"
              @click="openImagePicker('album')"
            >
              从相册选择
            </button>
          </div>
          <input
            ref="cameraInput"
            class="image-file-input"
            type="file"
            accept="image/*"
            capture="environment"
            tabindex="-1"
            aria-hidden="true"
            @change="handleImageChange"
          />
          <input
            ref="albumInput"
            class="image-file-input"
            type="file"
            accept="image/*"
            tabindex="-1"
            aria-hidden="true"
            @change="handleImageChange"
          />
        </div>
        <p class="muted image-help">
          OCR/识图未接入，图片只在本机对照参考、不上传、不参与诊断；请对照图片手动录入步骤，并在“校对”页检查切分结果。
        </p>
        <p v-if="imageError" class="error inline-error" role="alert">
          {{ imageError }}
        </p>
        <div v-if="previewUrl" class="image-preview" aria-live="polite">
          <div class="image-preview-header">
            <span class="muted">{{ previewName }}</span>
            <button type="button" class="danger" @click="removeImage">移除图片</button>
          </div>
          <img
            :src="previewUrl"
            alt="已选择的对照图片预览"
            class="image-preview-content"
          />
        </div>
      </div>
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
