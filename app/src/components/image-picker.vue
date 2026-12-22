<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'

const props = defineProps({
  demo: {
    type: Boolean,
    default: false,
  },
})

const imageError = ref('')
const previewUrl = ref('')
const previewName = ref('')
const cameraInput = ref(null)
const albumInput = ref(null)
const maxImageBytes = 10 * 1024 * 1024

const fieldLabel = computed(() =>
  props.demo ? '对照图片（仅本机预览）' : '对照图片（可选）',
)
const helpText = computed(() =>
  props.demo
    ? '演示模式：图片只在本机预览，不上传、不写入数据库，也不参与诊断；OCR/识图未接入，请对照图片手动录入步骤，并在“校对”页检查切分结果。'
    : 'OCR/识图未接入，图片只在本机对照参考、不上传、不参与诊断；请对照图片手动录入步骤，并在“校对”页检查切分结果。',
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

onBeforeUnmount(releasePreview)
</script>

<template>
  <div class="image-entry">
    <div class="field">
      <span>{{ fieldLabel }}</span>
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
    <p class="muted image-help">{{ helpText }}</p>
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
</template>
