<script setup>
import { computed } from 'vue'
import { splitMath } from '../math-text.js'

const props = defineProps({
  text: {
    type: [String, Number],
    default: '',
  },
})

const parts = computed(() => splitMath(props.text))
</script>

<template>
  <span class="math-text"><template v-for="(part, index) in parts" :key="index"><sup v-if="part.type === 'sup'">{{ part.value }}</sup><template v-else>{{ part.value }}</template></template></span>
</template>
