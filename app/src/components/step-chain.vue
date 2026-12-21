<script setup>
defineProps({
  steps: {
    type: Array,
    default: () => [],
  },
})
</script>

<template>
  <ol v-if="steps.length" class="step-list">
    <li v-for="step in steps" :key="step.step_id || step._key || step.seq" class="step-row">
      <span class="step-number">{{ step.seq }}</span>
      <div>
        <div>{{ step.content || step.latex || '（空步骤）' }}</div>
        <span v-if="step.source === 'split'" class="badge">自动切分</span>
        <span v-else-if="step.source === 'manual'" class="badge">手动校对</span>
      </div>
    </li>
  </ol>
  <p v-else class="muted">当前步骤链为空。</p>
</template>
