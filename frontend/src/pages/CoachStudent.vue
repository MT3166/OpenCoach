<script setup lang="ts">
import { ref, shallowRef, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import type { StudentDetail, Lesson, Page, Credit, Wallet, Kind, CorrectionResult } from '../api/types'
import { api, write } from '../api/client'
import { useResource, useAction } from '../lib/useResource'
import { kinds } from '../lib/format'
import WalletSummary from '../components/WalletSummary.vue'
import LessonList from '../components/LessonList.vue'
import ResourceState from '../components/ResourceState.vue'
import FormFeedback from '../components/FormFeedback.vue'
import Field from '../components/Field.vue'
import Pagination from '../components/Pagination.vue'
import CreatePlan from '../components/CreatePlan.vue'
import CorrectionForm from '../components/CorrectionForm.vue'
import CreditLedger from '../components/CreditLedger.vue'
import { session } from '../state/session'

const route=useRoute(),page=ref(1),creditPage=ref(1)
const {data,error:loadError,loading,refresh}=useResource<StudentDetail>(() => `/api/v1/coach/students/${route.params.id}/`)
const history=useResource<Page<Lesson>>(() => `/api/v1/coach/lessons/?student_id=${route.params.id}&page=${page.value}`)
const credits=useResource<Page<Credit>>(() => `/api/v1/coach/students/${route.params.id}/credits/?page=${creditPage.value}`)
const kind=ref<Kind>('private'),units=ref<number | null>(null),adding=ref(false),invite=ref(''),expiresOn=ref('')
const correcting=ref<Credit | null>(null),correctUnits=ref<number | null>(null)
function openCorrection(entry:Credit){correcting.value=entry;correctUnits.value=entry.effective_units}
async function reloadCorrection(){
  if(correcting.value){
    const latest=await api<{target:Credit;wallets:Wallet[]}>(`/api/v1/coach/students/${route.params.id}/credits/${correcting.value.id}/corrections/`)
    correcting.value=latest.target
    if(data.value)data.value={...data.value,wallets:latest.wallets}
  }
  await credits.refresh();if(credits.error.value)throw credits.error.value
}
async function corrected(result:CorrectionResult){
  if(data.value)data.value={...data.value,wallets:result.wallets}
  correcting.value=null;notice.value='更正已保存，课时账目已同步。'
  await Promise.all([refresh(),credits.refresh()])
}
const purchaseAttempt=shallowRef<{kind:Kind;units:number|null;expires_on:string|null;operation_key:string} | null>(null)
const {busy,error,notice,run}=useAction()
async function addCredits(){
  if(!purchaseAttempt.value)purchaseAttempt.value={kind:kind.value,units:units.value,expires_on:expiresOn.value||null,operation_key:crypto.randomUUID()}
  const result=await run(() => write<{wallets:Wallet[]}>(`/api/v1/coach/students/${route.params.id}/credits/`,purchaseAttempt.value),'续课已录入，课包已更新。')
  if(result){if(data.value)data.value={...data.value,wallets:result.wallets};purchaseAttempt.value=null;units.value=null;expiresOn.value='';adding.value=false;await Promise.all([refresh(),credits.refresh()])}
}
async function recheckPurchase(){
  const checked=await run(async()=>{creditPage.value=1;await nextTick();await Promise.all([refresh(),credits.refresh()]);if(loadError.value)throw loadError.value;if(credits.error.value)throw credits.error.value;return true},'已刷新课时流水，请核对本次续课是否已入账，再决定是否重新录入。')
  if(checked)purchaseAttempt.value=null
}
async function issueInvite(){const result=await run(() => write<{url:string}>(`/api/v1/coach/students/${route.params.id}/invitations/`));if(result)invite.value=result.url}
async function copyInvite(){try{await navigator.clipboard.writeText(invite.value);notice.value='邀请链接已复制。'}catch{notice.value='请选中下方链接复制。'}}
</script>

<template>
  <RouterLink class="back-link" to="/coach/students/">返回学员</RouterLink>
  <ResourceState :error="loadError" :loading="loading && !data" @retry="refresh" />
  <template v-if="data">
    <div class="page-heading desk-title">
      <div>
        <h1>{{ data.student.name }}</h1>
        <p v-if="data.username">登录账号 {{ data.username }}</p>
        <p v-else>{{ data.student.registered ? '账号已绑定' : '档案已创建，可以先记课，再邀请学员加入。' }}</p>
      </div>
      <RouterLink class="button primary" :to="`/coach/lessons/new/?student=${data.student.id}`">记一节课</RouterLink>
    </div>
    <WalletSummary :wallets="data.wallets" />
    <div class="actions">
      <button class="button secondary" @click="adding = !adding">录入续课</button>
      <button v-if="!data.student.registered" class="button secondary" :disabled="busy" @click="issueInvite">生成邀请链接</button>
    </div>
    <FormFeedback :error="error" :notice="notice" />
    <div v-if="invite" class="surface copy-row">
      <Field label="邀请链接 · 7 天有效"><input :value="invite" readonly @focus="($event.target as HTMLInputElement).select()" /></Field>
      <button class="button secondary" @click="copyInvite">复制链接</button>
    </div>
    <form v-if="adding" class="surface stack-form compact-form" @submit.prevent="addCredits">
      <h2>录入购买的课时</h2>
      <div class="form-grid">
        <Field label="课包类型"><select v-model="kind" :disabled="!!purchaseAttempt || busy"><option value="private">一对一私教</option><option value="group">小班课</option></select></Field>
        <Field label="新增次数" :errors="error?.fields.units"><input v-model.number="units" type="number" min="1" max="10000" step="1" required :disabled="!!purchaseAttempt || busy" /></Field>
        <Field label="到期日（选填）" hint="留空为长期有效，到期日当天仍可用。" :errors="error?.fields.expires_on"><input v-model="expiresOn" type="date" :disabled="!!purchaseAttempt || busy" /></Field>
      </div>
      <p v-if="purchaseAttempt && error" class="hint">结果未确认时请重试这次录入；需要修改内容，请先核对课时流水。</p>
      <div class="actions"><button class="button primary" :disabled="busy">{{ busy ? '正在录入…' : purchaseAttempt ? '重试这次续课录入' : '确认录入' }}</button><button v-if="purchaseAttempt && error" type="button" class="button secondary" :disabled="busy" @click="recheckPurchase">核对最新流水</button></div>
    </form>
    <div class="actions">
      <RouterLink class="button secondary" :to="{ path: '/coach/bookings/', query: { student_id: data.student.id, status: 'all' } }">学员预约</RouterLink>
      <RouterLink class="button secondary" :to="{ path: '/coach/plans/', query: { student_id: data.student.id } }">学员课后练习</RouterLink>
    </div>
    <section class="desk-section">
      <div class="desk-head"><h2>本月到课记录</h2><span>{{ data.attendance.period }}</span></div>
      <div class="attendance-summary">
        <span>预约到课 <strong>{{ data.attendance.scheduled_attended }}</strong> 次</span>
        <span>直接记课 <strong>{{ data.attendance.direct_attended }}</strong> 次</span>
        <span>缺席 <strong>{{ data.attendance.scheduled_missed }}</strong> 次</span>
        <span>取消 <strong>{{ data.attendance.scheduled_cancelled }}</strong> 次</span>
        <span>待确认 <strong>{{ data.attendance.pending }}</strong> 次</span>
      </div>
      <p class="hint">预约到课率：{{ data.attendance.scheduled_rate === null ? '暂无已确认出勤' : `${data.attendance.scheduled_rate}%` }}。仅按已处理预约统计，直接记课单独计数。</p>
    </section>
    <section class="desk-section">
      <div class="desk-head"><h2>上课历史</h2></div>
      <ResourceState :error="history.error.value" :loading="history.loading.value" @retry="history.refresh" />
      <div v-if="history.data.value"><LessonList :items="history.data.value.items" coach /></div>
      <Pagination v-if="history.data.value" :page="page" :page-size="history.data.value.pagination.page_size" :total="history.data.value.pagination.total" @change="page = $event" />
    </section>
    <details class="secondary-section desk-section">
      <summary>课时流水</summary>
      <ResourceState :error="credits.error.value" :loading="credits.loading.value" @retry="credits.refresh" />
      <div v-if="credits.data.value" class="ledger">
        <CorrectionForm v-if="correcting" :key="correcting.id" :title="`更正${kinds[correcting.kind]}购买次数`" :url="`/api/v1/coach/students/${route.params.id}/credits/${correcting.id}/corrections/`" :fields="{units:correctUnits??0,expected_revision:correcting.correction_revision??0}" :impact="(correctUnits??0)-(correcting.effective_units??correcting.units)" :wallet="data.wallets.find(item=>item.kind===correcting?.kind)" :blocked="correctUnits===null || correctUnits===correcting.effective_units" :reload="reloadCorrection" @saved="corrected" @cancel="correcting=null"><template #default="{locked}"><Field label="正确购买次数（0表示作废该笔录入）"><input v-model.number="correctUnits" type="number" min="0" max="10000" step="1" required :disabled="locked" /></Field></template></CorrectionForm>
        <CreditLedger :items="credits.data.value.items" :can-correct="session?.features?.corrections_enabled && !correcting" @correct="openCorrection" />
        <Pagination :page="creditPage" :page-size="credits.data.value.pagination.page_size" :total="credits.data.value.pagination.total" @change="creditPage = $event" />
      </div>
    </details>
    <details class="secondary-section desk-section"><summary>布置课后练习</summary><CreatePlan :student-id="data.student.id" /></details>
  </template>
</template>
