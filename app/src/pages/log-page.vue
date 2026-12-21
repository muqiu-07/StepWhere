<script setup>
import { onMounted, ref } from 'vue'
import { getLearnerId, getMistakeLogs } from '../api-client.js'
import MistakeSummary from '../components/mistake-summary.vue'

const learnerId = getLearnerId()
const counts = ref({
  概念: 0,
  计算: 0,
  审题: 0,
  方法: 0,
})
const patterns = ref([])
const loading = ref(true)
const error = ref('')

async function loadLogs() {
  loading.value = true
  error.value = ''
  try {
    const result = await getMistakeLogs(learnerId)
    counts.value = result.error_type_counts
    patterns.value = result.mistake_patterns
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

onMounted(loadLogs)
</script>

<template>
  <section>
    <div class="card">
      <p class="eyebrow">匿名学习者 {{ learnerId }}</p>
      <h2>失误统计</h2>
      <p class="muted">这里只展示当前匿名学习者的记录，不做排名。</p>
      <div class="actions">
        <button type="button" class="secondary" :disabled="loading" @click="loadLogs">
          {{ loading ? '正在加载…' : '刷新日志' }}
        </button>
      </div>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </div>
    <MistakeSummary v-if="!loading && !error" :counts="counts" :patterns="patterns" />
  </section>
</template>
