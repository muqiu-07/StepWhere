<script setup>
import MathText from './math-text.vue'

defineProps({
  hint: {
    type: Object,
    required: true,
  },
})
</script>

<template>
  <article class="card">
    <p class="eyebrow">只针对第 {{ hint.k }} 步</p>
    <h3>第 {{ hint.k }} 步提示</h3>
    <p><MathText :text="hint.hint_text" /></p>
    <span class="badge">只针对第 {{ hint.k }} 步</span>
  </article>
</template>
