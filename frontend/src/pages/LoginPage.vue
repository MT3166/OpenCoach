<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { Button as VanButton } from 'vant'
import 'vant/es/button/style/index'
import { login, session, logout, loadSession, logoutPending, authMessage } from '../state/session'
import { useAction } from '../lib/useResource'
import Field from '../components/Field.vue'
import FormFeedback from '../components/FormFeedback.vue'
const username = ref(''), password = ref('')
const { busy, error, run } = useAction()
const router = useRouter(), route = useRoute()
async function submit() {
  const result = await run(() => login(username.value,password.value))
  if (result) {
    password.value = ''
    const next = typeof route.query.next==='string' ? route.query.next : ''
    await router.replace(next.startsWith('/') && !next.startsWith('//') && router.resolve(next).matched.length ? next : result.user?.role==='coach' ? '/coach/' : '/student/')
  }
}
async function retryLogout() { await run(async () => { await loadSession(); await logout() }) }
</script>
<template>
  <main class="h5-auth">
    <div class="brand"><span class="brand-mark" aria-hidden="true">{{ session?.brand.coach_name.slice(0, 1) }}</span>{{ session?.brand.display_name }}</div>
    <header class="spotlight">
      <h1>登录</h1>
      <p>使用教练或学员账号查看课程和训练记录。</p>
    </header>
    <section class="surface auth-form">
      <div v-if="logoutPending" class="stack-form">
        <p class="feedback error" role="alert">{{ authMessage }}</p>
        <VanButton type="primary" block :loading="busy" @click="retryLogout">重试退出</VanButton>
        <FormFeedback :error="error" />
      </div>
      <form v-else class="stack-form" @submit.prevent="submit">
        <Field label="账号" :errors="error?.fields.username">
          <input v-model="username" name="username" autocomplete="username" autocapitalize="none" spellcheck="false" required maxlength="150" enterkeyhint="next" />
        </Field>
        <Field label="密码" :errors="error?.fields.password">
          <input v-model="password" name="password" autocomplete="current-password" type="password" enterkeyhint="go" required />
        </Field>
        <FormFeedback :error="error" />
        <VanButton type="primary" native-type="submit" block :loading="busy" loading-text="正在登录…">登录</VanButton>
      </form>
      <p class="auth-help">首次加入？使用教练发给你的邀请链接设置账号。</p>
    </section>
  </main>
</template>
