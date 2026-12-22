<script setup>
import { demoState, probeBackend } from '../demo-mode.js'
import ServerSettings from './server-settings.vue'
</script>

<template>
  <aside v-if="demoState.demoMode" class="demo-banner" role="alert">
    <strong>{{ demoState.notice }} · 当前内容只读，不创建作答、不写入数据库</strong>
    <button type="button" class="secondary" :disabled="demoState.checking" @click="probeBackend">
      {{ demoState.checking ? '正在检查…' : '重试连接' }}
    </button>
    <ServerSettings compact />
  </aside>
</template>
