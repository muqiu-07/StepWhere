import { createApp } from 'vue'
import AppRoot from './app-root.vue'
import router from './router.js'
import './styles.css'

createApp(AppRoot).use(router).mount('#app')
