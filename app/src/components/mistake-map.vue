<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  counts: {
    type: Object,
    default: () => ({}),
  },
  patterns: {
    type: Array,
    default: () => [],
  },
  refreshKey: {
    type: Number,
    default: 0,
  },
})

const ERROR_TYPES = ['概念', '计算', '审题', '方法']
const PRACTICE_CASE_IDS = Array.from(
  { length: 10 },
  (_, index) => `case_${901 + index}`,
)
const variantLabels = {
  not_assigned: '未分配变式',
  assigned: '变式进行中',
  passed: '变式已通过',
  failed: '变式未通过',
}

const practiceRecords = ref({})

function isPlainObject(value) {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value)
}

function loadPracticeRecords() {
  try {
    const parsed = JSON.parse(
      localStorage.getItem('stepwhere_practice_v1') || 'null',
    )
    practiceRecords.value = isPlainObject(parsed?.records)
      ? parsed.records
      : {}
  } catch {
    practiceRecords.value = {}
  }
}

function isPracticeCaseId(caseId) {
  return /^case_9(?:0[1-9]|10)$/.test(caseId)
}

function displayCount(errorType) {
  const value = Number(props.counts?.[errorType])
  return Number.isFinite(value) ? value : 0
}

function barWidth(errorType) {
  const total = ERROR_TYPES.reduce(
    (sum, type) => sum + Math.max(0, displayCount(type)),
    0,
  )
  if (!total) {
    return 0
  }
  return Math.round((Math.max(0, displayCount(errorType)) / total) * 100)
}

function sortedPatterns(errorType) {
  return props.patterns
    .filter((pattern) => pattern?.error_type === errorType)
    .slice()
    .sort(
      (left, right) =>
        Number(right.occurrence_count || 0) -
          Number(left.occurrence_count || 0) ||
        String(right.last_seen_at || '').localeCompare(
          String(left.last_seen_at || ''),
        ),
    )
}

function variantStates(caseId) {
  return props.patterns
    .filter(
      (pattern) =>
        Array.isArray(pattern?.case_ids) &&
        pattern.case_ids.includes(caseId) &&
        ['assigned', 'failed'].includes(pattern.variant_status),
    )
    .map((pattern) => pattern.variant_status)
}

const typeGroups = computed(() =>
  ERROR_TYPES.map((errorType) => ({
    errorType,
    count: displayCount(errorType),
    width: barWidth(errorType),
    patterns: sortedPatterns(errorType),
  })),
)

const hasMapData = computed(
  () =>
    props.patterns.length > 0 ||
    ERROR_TYPES.some((errorType) => displayCount(errorType) > 0),
)

const retestCandidates = computed(() =>
  PRACTICE_CASE_IDS.flatMap((caseId) => {
    const record = practiceRecords.value?.[caseId]
    if (
      isPlainObject(record) &&
      (record.selfAssessment === 'correct' ||
        record.retryResult === 'correct')
    ) {
      return []
    }
    return [
      {
        caseId,
        status: isPlainObject(record) ? '未改对' : '未练',
        variants: [...new Set(variantStates(caseId))],
      },
    ]
  }),
)

watch(
  () => props.refreshKey,
  loadPracticeRecords,
)

loadPracticeRecords()
</script>

<template>
  <section class="mistake-map" aria-label="错因地图">
    <div class="card">
      <p class="eyebrow">F3 · 错因地图</p>
      <h2>四类错因分布</h2>
      <p class="muted">仅展示当前匿名日志的既有计数与记录，不做预测或排名。</p>

      <p v-if="!hasMapData" class="mistake-map-empty">暂无错因地图数据</p>
      <template v-else>
        <div class="mistake-type-grid">
          <div
            v-for="group in typeGroups"
            :key="group.errorType"
            class="metric mistake-type-card"
          >
            <span class="muted">{{ group.errorType }}</span>
            <strong>{{ group.count }}</strong>
            <div class="mistake-bar" aria-hidden="true">
              <span :style="{ width: `${group.width}%` }"></span>
            </div>
          </div>
        </div>

        <div
          v-for="group in typeGroups"
          :key="`detail-${group.errorType}`"
          class="mistake-type-detail"
        >
          <h3>{{ group.errorType }} · {{ group.count }} 次</h3>
          <p v-if="!group.patterns.length" class="muted">
            当前没有该类型的聚合记录。
          </p>
          <article
            v-for="pattern in group.patterns"
            :key="pattern.pattern_id"
            class="mistake-pattern"
          >
            <div class="pattern-heading">
              <div>
                <p class="eyebrow">{{ pattern.concept_tag }}</p>
                <strong>出现 {{ pattern.occurrence_count }} 次</strong>
              </div>
              <span class="badge">
                {{ variantLabels[pattern.variant_status] || pattern.variant_status }}
              </span>
            </div>
            <p>
              关联题目：
              <template v-for="(caseId, index) in pattern.case_ids" :key="caseId">
                <router-link
                  v-if="isPracticeCaseId(caseId)"
                  :to="{ path: '/practice', query: { case: caseId } }"
                >
                  {{ caseId }}
                </router-link>
                <span v-else>{{ caseId }}</span>
                <span v-if="index < pattern.case_ids.length - 1">、</span>
              </template>
            </p>
            <p class="muted">最近：{{ pattern.last_seen_at }}</p>
          </article>
        </div>
      </template>
    </div>

    <div class="card today-retest">
      <div class="pattern-heading">
        <div>
          <p class="eyebrow">F3 · 今日复测</p>
          <h2>未练或未改对的演练题</h2>
        </div>
        <router-link class="retest-all-link" to="/practice">
          去 /practice
        </router-link>
      </div>
      <p class="muted">
        候选只由本机练习记录决定，不按错因给演练题打标签。
      </p>

      <p v-if="!retestCandidates.length" class="muted">
        暂无可复测题目，10 道演练题已验证通过或尚未形成待复测记录。
      </p>
      <div v-else class="retest-list">
        <router-link
          v-for="item in retestCandidates"
          :key="item.caseId"
          class="retest-row"
          :to="{ path: '/practice', query: { case: item.caseId } }"
        >
          <strong>{{ item.caseId }}</strong>
          <span class="badge">{{ item.status }}</span>
          <span v-if="item.variants.length" class="muted">
            变式：{{ item.variants.map((value) => variantLabels[value]).join('、') }}
          </span>
        </router-link>
      </div>
    </div>
  </section>
</template>
