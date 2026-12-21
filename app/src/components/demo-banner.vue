<script setup>
import { demoState, probeBackend } from '../demo-mode.js'
</script>

<template>
  <aside v-if="demoState.demoMode" class="demo-banner" role="alert">
    <strong>{{ demoState.notice }}</strong>
    <span>当前内容只读，不创建作答、不写入数据库。</span>
    <button type="button" class="secondary" :disabled="demoState.checking" @click="probeBackend">
      {{ demoState.checking ? '正在检查…' : '重试连接' }}
    </button>
  </aside>
</template>
