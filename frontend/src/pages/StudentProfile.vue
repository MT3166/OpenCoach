<script setup lang="ts">
import {ref} from 'vue'
import type {Student,Wallet,Credit,Page} from '../api/types'
import {useResource} from '../lib/useResource'
import CreditLedger from '../components/CreditLedger.vue'
import WalletSummary from '../components/WalletSummary.vue'
import ResourceState from '../components/ResourceState.vue'
import Pagination from '../components/Pagination.vue'
import { session } from '../state/session'
const page=ref(1)
const {data,error,loading,refresh}=useResource<{student:Student;wallets:Wallet[]}>(()=>'/api/v1/student/profile/')
const credits=useResource<Page<Credit>>(()=>`/api/v1/student/credits/?page=${page.value}`)
</script>
<template><div class="desk-title"><h1>我的课包</h1></div><p v-if="session?.user" class="profile-account">登录账号 {{ session.user.username }}</p><ResourceState :error="error" :loading="loading" @retry="refresh" /><WalletSummary v-if="data" :wallets="data.wallets" /><p class="hint">预约预占课时，完课后才消耗。续课请联系教练，录入后这里会同步更新。</p><section class="desk-section"><div class="desk-head"><h2>课时流水</h2></div><ResourceState :error="credits.error.value" :loading="credits.loading.value" @retry="credits.refresh" /><div v-if="credits.data.value" class="ledger"><CreditLedger :items="credits.data.value.items" /></div><Pagination v-if="credits.data.value" :page="page" :page-size="credits.data.value.pagination.page_size" :total="credits.data.value.pagination.total" @change="page=$event" /></section></template>
<style scoped>
.profile-account { font-size: 13px; margin-bottom: 12px; }
</style>
