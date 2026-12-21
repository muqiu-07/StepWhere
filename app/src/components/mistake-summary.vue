<script setup>
defineProps({
  counts: {
    type: Object,
    default: () => ({}),
  },
  patterns: {
    type: Array,
    default: () => [],
  },
})

const statusLabels = {
  not_assigned: '未分配变式',
  assigned: '变式进行中',
  passed: '变式已通过',
  failed: '变式未通过',
}
</script>

<template>
  <section>
    <div class="metric-grid">
      <div v-for="(count, errorType) in counts" :key="errorType" class="metric">
        <span class="muted">{{ errorType }}</span>
        <strong>{{ count }}</strong>
      </div>
    </div>

    <div v-if="!patterns.length" class="card">
      <p class="muted">暂无失误统计。</p>
    </div>

    <div v-for="pattern in patterns" :key="pattern.pattern_id" class="card">
      <div class="pattern-heading">
        <div>
          <p class="eyebrow">{{ pattern.error_type }} · {{ pattern.concept_tag }}</p>
          <h3>出现 {{ pattern.occurrence_count }} 次</h3>
        </div>
        <span class="badge">{{ statusLabels[pattern.variant_status] || pattern.variant_status }}</span>
      </div>
      <p>关联题目：{{ pattern.case_ids.join('、') }}</p>
      <p v-if="pattern.variant_case_id" class="muted">
        变式题目：{{ pattern.variant_case_id }}
      </p>
      <p class="muted">
        首次：{{ pattern.first_seen_at }} · 最近：{{ pattern.last_seen_at }}
      </p>
    </div>
  </section>
</template>
