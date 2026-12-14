<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { session, logout } from '../state/session'
import { useAction } from '../lib/useResource'
import Icon from './Icon.vue'
import FormFeedback from './FormFeedback.vue'
const router = useRouter(), route = useRoute()
const { busy, error, run } = useAction()
const coach = computed(() => session.value?.user?.role==='coach')
const accountOpen = ref(false)
watch(() => route.path, () => { accountOpen.value = false })
const links = computed(() => coach.value ? [
  { to: '/coach/', label: '记课', icon: 'home', paths: ['/coach/lessons/', '/coach/bookings/'] },
  { to: '/coach/students/', label: '学员', icon: 'people' },
  { to: '/coach/sessions/', label: '排课', icon: 'calendar' },
  { to: '/coach/reports/', label: '月报', icon: 'chart' },
  { to: '/coach/plans/', label: '课后指导', icon: 'book' },
] : [
  { to: '/student/', label: '首页', icon: 'home', paths: [] },
  { to: '/student/sessions/', label: '约课', icon: 'calendar', paths: ['/student/sessions/', '/student/bookings/'] },
  { to: '/student/training/', label: '记录', icon: 'book', paths: ['/student/training/', '/student/plans/'] },
  { to: '/student/profile/', label: '我的课包', icon: 'people' },
])
const active = computed(() => links.value.find(link =>
  route.path === link.to || (link.paths ?? [link.to]).some(path => route.path.startsWith(path)),
)?.to)
async function exit() { try { await run(logout) } finally { await router.replace('/login/') } }
</script>
<template>
  <div class="app-shell">
    <header class="app-header">
      <RouterLink :to="coach ? '/coach/' : '/student/'" class="brand">
        <span class="brand-mark" aria-hidden="true">{{ session?.brand.coach_name.slice(0, 1) }}</span>
        <span>{{ session?.brand.display_name }}</span>
      </RouterLink>
      <div class="account-control" @keydown.esc="accountOpen = false" @focusout="!($event.currentTarget as HTMLElement).contains($event.relatedTarget as Node | null) && (accountOpen = false)">
        <button type="button" class="account-toggle" :aria-expanded="accountOpen" @click="accountOpen = !accountOpen">{{ coach ? '教练端' : '学员端' }}<Icon name="next" /></button>
        <div v-if="accountOpen" class="account-options">
          <span>{{ session?.user?.display_name }}</span>
          <button type="button" :disabled="busy" @mousedown.prevent @click="exit"><Icon name="logout" />退出登录</button>
        </div>
      </div>
    </header>
    <main class="main" id="main-content"><FormFeedback :error="error" /><slot /></main>
    <nav class="app-nav" aria-label="主要导航">
      <RouterLink v-for="link in links" :key="link.to" :to="link.to" custom v-slot="{ href, navigate }">
        <a :href="href" :class="{ active: active === link.to }"
          :aria-current="active === link.to ? 'page' : undefined" @click="navigate">
          <Icon :name="link.icon" /><span>{{ link.label }}</span>
        </a>
      </RouterLink>
    </nav>
  </div>
</template>
