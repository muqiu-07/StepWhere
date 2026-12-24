<script setup>
import { computed, onMounted, ref } from 'vue'
import MathText from './math-text.vue'

const props = defineProps({
  hint: {
    type: Object,
    required: true,
  },
  stepText: {
    type: String,
    default: '',
  },
})

const glossaryLoaders = import.meta.glob('../fixtures/glossary.json', {
  import: 'default',
})
const emptyGlossary = () => ({ notice: '', terms: [] })
const glossary = ref(emptyGlossary())
const activeTerm = ref('')

function isPlainObject(value) {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value)
}

function hasExactKeys(value, expected) {
  const actual = Object.keys(value).sort()
  return (
    actual.length === expected.length &&
    actual.every((key, index) => key === expected[index])
  )
}

function isValidGlossary(value) {
  if (
    !isPlainObject(value) ||
    !hasExactKeys(value, ['notice', 'terms']) ||
    value.notice !== '概念小卡：仅解释术语，不提供本题答案，不计入评测' ||
    !Array.isArray(value.terms)
  ) {
    return false
  }
  if (
    value.terms.length < 15 ||
    value.terms.length > 20 ||
    new Set(value.terms.map((item) => item?.term)).size !== value.terms.length
  ) {
    return false
  }
  return value.terms.every(
    (item) =>
      isPlainObject(item) &&
      hasExactKeys(item, [
        'aliases',
        'condition',
        'mini_example',
        'one_liner',
        'term',
      ]) &&
      typeof item.term === 'string' &&
      item.term.length > 0 &&
      Array.isArray(item.aliases) &&
      item.aliases.every(
        (alias) => typeof alias === 'string' && alias.length > 0,
      ) &&
      new Set(item.aliases).size === item.aliases.length &&
      typeof item.one_liner === 'string' &&
      item.one_liner.length <= 60 &&
      typeof item.condition === 'string' &&
      item.condition.length <= 80 &&
      typeof item.mini_example === 'string' &&
      item.mini_example.length <= 100,
  )
}

function foldAscii(value) {
  return String(value ?? '').replace(/[A-Z]/g, (letter) => letter.toLowerCase())
}

function firstMatchIndex(term, haystack) {
  const needles = [term.term, ...term.aliases]
    .map(foldAscii)
    .filter(Boolean)
  const positions = needles
    .map((needle) => haystack.indexOf(needle))
    .filter((position) => position >= 0)
  return positions.length ? Math.min(...positions) : -1
}

const matchedConcepts = computed(() => {
  const haystack = foldAscii(
    `${props.hint?.hint_text || ''} ${props.stepText || ''}`,
  )
  return glossary.value.terms
    .map((term, order) => ({
      term,
      order,
      position: firstMatchIndex(term, haystack),
    }))
    .filter((item) => item.position >= 0)
    .sort(
      (left, right) =>
        left.position - right.position || left.order - right.order,
    )
    .slice(0, 4)
    .map((item) => item.term)
})

const activeConcept = computed(
  () =>
    matchedConcepts.value.find((item) => item.term === activeTerm.value) ||
    null,
)

function toggleConcept(term) {
  activeTerm.value = activeTerm.value === term ? '' : term
}

async function loadGlossary() {
  const loader = glossaryLoaders['../fixtures/glossary.json']
  if (!loader) {
    return
  }
  try {
    const loaded = await loader()
    if (isValidGlossary(loaded)) {
      glossary.value = loaded
    }
  } catch {
    glossary.value = emptyGlossary()
  }
}

onMounted(loadGlossary)
</script>

<template>
  <article class="card">
    <p class="eyebrow">只针对第 {{ hint.k }} 步</p>
    <h3>第 {{ hint.k }} 步提示</h3>
    <p><MathText :text="hint.hint_text" /></p>
    <span class="badge">只针对第 {{ hint.k }} 步</span>
  </article>
  <section
    v-if="matchedConcepts.length"
    class="concept-panel"
    aria-label="相关概念"
  >
    <p class="concept-notice">{{ glossary.notice }}</p>
    <div class="concept-chips">
      <span>相关概念：</span>
      <button
        v-for="concept in matchedConcepts"
        :key="concept.term"
        type="button"
        class="concept-chip"
        :class="{ active: activeTerm === concept.term }"
        :aria-expanded="activeTerm === concept.term"
        @click="toggleConcept(concept.term)"
      >
        {{ concept.term }}
      </button>
    </div>
    <article v-if="activeConcept" class="concept-detail">
      <div class="concept-heading">
        <h4><MathText :text="activeConcept.term" /></h4>
        <button
          type="button"
          class="secondary concept-close"
          @click="toggleConcept(activeConcept.term)"
        >
          关闭
        </button>
      </div>
      <p><strong>一句话：</strong><MathText :text="activeConcept.one_liner" /></p>
      <p><strong>条件：</strong><MathText :text="activeConcept.condition" /></p>
      <p>
        <strong>自查例：</strong><MathText :text="activeConcept.mini_example" />
      </p>
    </article>
  </section>
</template>
