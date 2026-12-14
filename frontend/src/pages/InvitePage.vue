<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button as VanButton } from 'vant'
import 'vant/es/button/style/index'
import { acceptInvite, session } from '../state/session'
import { useResource, useAction } from '../lib/useResource'
import Field from '../components/Field.vue'
import FormFeedback from '../components/FormFeedback.vue'
import ResourceState from '../components/ResourceState.vue'
const route = useRoute(), router = useRouter()
const { data, error: loadError, loading, refresh } = useResource<{student_name:string;expires_at:string}>(() => `/api/v1/invitations/${encodeURIComponent(String(route.params.token))}/`)
const username = ref(''), password = ref(''), confirmation = ref('')
const { busy, error, run } = useAction()
async function submit() {
  await run(() => acceptInvite(String(route.params.token),username.value,password.value,confirmation.value))
  if (!error.value && !busy.value && session.value?.user) { password.value=''; confirmation.value=''; await router.replace('/student/') }
}
</script>
<template>
  <main class="h5-auth">
    <div class="brand"><span class="brand-mark" aria-hidden="true">{{ session?.brand.coach_name.slice(0, 1) }}</span>{{ session?.brand.display_name }}</div>
    <ResourceState :error="loadError" :loading="loading" @retry="refresh" />
    <header v-if="data" class="spotlight">
      <h1>{{ data.student_name }}，欢迎加入</h1>
      <p>设置账号后，就能约课并查看训练记录。</p>
    </header>
    <section v-if="data" class="surface auth-form">
      <form class="stack-form" @submit.prevent="submit">
        <Field label="设置账号" :errors="error?.fields.username"><input v-model="username" required autocomplete="username" autocapitalize="none" spellcheck="false" maxlength="150" /></Field>
        <Field label="设置密码" hint="至少 8 位，建议组合字母与数字" :errors="error?.fields.password"><input v-model="password" required type="password" autocomplete="new-password" minlength="8" /></Field>
        <Field label="再次输入密码" :errors="error?.fields.password_confirm"><input v-model="confirmation" required type="password" autocomplete="new-password" /></Field>
        <FormFeedback :error="error" />
        <VanButton type="primary" native-type="submit" block :loading="busy" loading-text="正在加入…">加入并登录</VanButton>
      </form>
    </section>
    <RouterLink class="text-link" to="/login/">已有账号？前往登录</RouterLink>
  </main>
</template>
