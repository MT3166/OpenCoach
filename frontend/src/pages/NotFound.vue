<script setup lang="ts">
import Icon from '../components/Icon.vue'
</script>

<template>
  <main class="h5-auth">
    <section class="spotlight status-page">
      <h1>找不到页面</h1>
      <p>请检查链接，或回到首页继续。</p>
      <div class="spot-actions"><RouterLink class="highlight-action" to="/"><Icon name="home" />回到首页</RouterLink></div>
    </section>
  </main>
</template>
