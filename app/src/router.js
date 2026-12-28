import { createRouter, createWebHashHistory } from 'vue-router'
import CapturePage from './pages/capture-page.vue'
import ReviewPage from './pages/review-page.vue'
import DiagnosePage from './pages/diagnose-page.vue'
import RetryPage from './pages/retry-page.vue'
import LogPage from './pages/log-page.vue'
import PracticePage from './pages/practice-page.vue'
import WorkbenchPage from './pages/workbench-page.vue'

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', redirect: '/capture' },
    { path: '/capture', component: CapturePage },
    { path: '/review', component: ReviewPage },
    { path: '/diagnose', component: DiagnosePage },
    { path: '/retry', component: RetryPage },
    { path: '/log', component: LogPage },
    { path: '/practice', component: PracticePage },
    { path: '/workbench', component: WorkbenchPage },
  ],
})

export default router
