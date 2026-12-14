<script setup lang="ts">
import type { Wallet } from '../api/types'
import { date } from '../lib/format'
defineProps<{ wallets: Wallet[] }>()
</script>
<template>
  <div class="wallets">
    <section v-for="wallet in wallets" :key="wallet.kind" class="wallet" :class="{ 'has-balance': wallet.available > 0 }">
      <div class="wallet-heading"><h3>{{ wallet.label }}</h3><span>可用课时</span></div>
      <p class="wallet-value"><strong>{{ wallet.available }}</strong> 次</p>
      <div class="wallet-details"><span>有效 {{ wallet.remaining - wallet.expired }} 次</span><span>已预占 {{ wallet.reserved }} 次</span><span>已过期 {{ wallet.expired }} 次</span></div>
      <details v-if="wallet.expiring.length" class="expiry-reminder"><summary>7天内有课时到期</summary><p v-for="(item,index) in wallet.expiring" :key="index">{{ date(item.expires_on) }} 到期 · {{ item.units }} 次（含预占）</p><p>到期日当天有效，续课请联系教练。</p></details>
    </section>
  </div>
</template>

<style scoped>
.wallets { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; margin: 12px 0; }
.wallet { background: var(--surface); border-radius: 16px; padding: 16px 18px; color: var(--ink); }
.wallet.has-balance { background: var(--forest); color: white; }
.wallet-heading { display: flex; justify-content: space-between; gap: 12px; align-items: center; }
.wallet-heading h3 { font-size: 15px; font-weight: 600; }
.wallet-heading span { font-size: 12px; opacity: .8; }
.wallet-value { color: inherit; margin: 4px 0 12px; font-size: 14px; }
.wallet-value strong { font-family: inherit; font-size: 36px; font-weight: 650; }
.wallet-details { display: flex; flex-wrap: wrap; gap: 4px 16px; opacity: .88; font-size: 13px; }
.expiry-reminder { margin-top: 10px; border-top: 1px solid #ffffff45; }
.expiry-reminder summary::after { content: ''; width: 7px; height: 7px; margin-left: 10px; border-right: 1.5px solid; border-bottom: 1.5px solid; transform: rotate(45deg); }
.expiry-reminder[open] summary::after { transform: rotate(225deg); }
.expiry-reminder, .expiry-reminder p { color: inherit; }
</style>
