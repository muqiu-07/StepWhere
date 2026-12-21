<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  steps: {
    type: Array,
    default: () => [],
  },
  startSeq: {
    type: Number,
    default: 1,
  },
})

const emit = defineEmits(['update:steps'])
const rows = ref([])
let nextKey = 1

function makeRows(values) {
  return values.map((item, index) => ({
    _key: item._key || `editor-${nextKey++}`,
    seq: props.startSeq + index,
    content: item.content ?? '',
  }))
}

watch(
  () => props.steps,
  (values) => {
    rows.value = makeRows(Array.isArray(values) ? values : [])
  },
  { immediate: true, deep: true },
)

function commit() {
  rows.value.forEach((row, index) => {
    row.seq = props.startSeq + index
  })
  emit('update:steps', rows.value.map((row) => ({ ...row })))
}

function updateContent(index, event) {
  rows.value[index].content = event.target.value
  commit()
}

function removeRow(index) {
  rows.value.splice(index, 1)
  commit()
}

function moveRow(index, offset) {
  const target = index + offset
  if (target < 0 || target >= rows.value.length) {
    return
  }
  const [row] = rows.value.splice(index, 1)
  rows.value.splice(target, 0, row)
  commit()
}

function addRow() {
  rows.value.push({
    _key: `editor-${nextKey++}`,
    seq: props.startSeq + rows.value.length,
    content: '',
  })
  commit()
}
</script>

<template>
  <div class="stack">
    <p v-if="!rows.length" class="muted">当前没有步骤，可点击“新增一行”。</p>
    <div v-for="(row, index) in rows" :key="row._key" class="editor-row">
      <label class="field">
        <span class="muted">第 {{ row.seq }} 步</span>
        <textarea
          :value="row.content"
          rows="2"
          placeholder="输入这一行步骤"
          @input="updateContent(index, $event)"
        ></textarea>
      </label>
      <div class="row-actions">
        <button
          type="button"
          class="secondary"
          :disabled="index === 0"
          @click="moveRow(index, -1)"
        >
          上移
        </button>
        <button
          type="button"
          class="secondary"
          :disabled="index === rows.length - 1"
          @click="moveRow(index, 1)"
        >
          下移
        </button>
        <button type="button" class="danger" @click="removeRow(index)">删除</button>
      </div>
    </div>
    <div>
      <button type="button" class="secondary" @click="addRow">新增一行</button>
    </div>
  </div>
</template>
