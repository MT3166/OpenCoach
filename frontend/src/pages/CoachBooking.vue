<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import type { BookingDetail, Booking, BookingStatus, Exercise, Record, CorrectionResult, Wallet } from '../api/types'
import { write } from '../api/client'
import { useResource, useAction } from '../lib/useResource'
import { date, time, kinds, statuses } from '../lib/format'
import ResourceState from '../components/ResourceState.vue'
import FormFeedback from '../components/FormFeedback.vue'
import Field from '../components/Field.vue'
import ExerciseEditor from '../components/ExerciseEditor.vue'
import CreatePlan from '../components/CreatePlan.vue'
import RescheduleBooking from '../components/RescheduleBooking.vue'
import CorrectionForm from '../components/CorrectionForm.vue'
import CorrectionHistory from '../components/CorrectionHistory.vue'
import WalletSummary from '../components/WalletSummary.vue'
import { session } from '../state/session'
const route=useRoute(),note=ref(''),rows=ref<Exercise[]>([]),cancelPrompt=ref(false),planOpened=ref(false)
const {data,error:loadError,loading,refresh}=useResource<BookingDetail>(() => `/api/v1/coach/bookings/${route.params.id}/`)
const {busy,error,notice,run}=useAction()
const correcting=ref(false),outcome=ref<BookingStatus>('no_show_waived'),updatedWallets=ref<Wallet[] | null>(null)
const charged=(status:string)=>status==='completed' || status==='no_show_charged'
const impact=computed(()=>Number(charged(data.value?.booking.status || ''))-Number(charged(outcome.value)))
const choices=computed(()=>(['completed','no_show_charged','no_show_waived','cancelled'] as const).filter(value=>value!==data.value?.booking.status && (!data.value?.booking.session.cancelled || value==='cancelled')))
function openCorrection(){outcome.value=choices.value[0] || 'cancelled';correcting.value=true}
async function reloadCorrection(){await refresh();if(loadError.value)throw loadError.value}
async function corrected(result:CorrectionResult){
  if(data.value && 'session' in result.target)data.value={...data.value,booking:result.target}
  updatedWallets.value=result.wallets;correcting.value=false;notice.value='出勤更正已保存，课时账目已同步。'
  await refresh()
}
let initialized=false
watch(data,value=>{if(value && !initialized){note.value=value.record?.note || '';rows.value=structuredClone(value.record?.exercises || []);initialized=true}})
async function finish(outcome:BookingStatus){const result=await run(()=>write<Booking>(`/api/v1/coach/bookings/${route.params.id}/finish/`,{outcome}),'出勤已确认，课时账目已同步。');if(result)await refresh()}
async function cancel(){const result=await run(()=>write<Booking>(`/api/v1/coach/bookings/${route.params.id}/cancel/`),'预约已取消，预占已释放。');if(result){cancelPrompt.value=false;await refresh()}}
async function save(){const result=await run(()=>write<Record>(`/api/v1/coach/bookings/${route.params.id}/record/`,{note:note.value,exercises:rows.value},'PUT'),'这节课的记录已保存。');if(result && data.value)data.value={...data.value,record:result}}
</script>
<template>
  <RouterLink class="back-link" to="/coach/">返回今天的课</RouterLink>
  <ResourceState :error="loadError" :loading="loading && !data" @retry="refresh" />
  <template v-if="data">
    <div class="desk-title">
      <div><h1>{{ data.student.name }}的这节课</h1><p>{{ date(data.booking.session.start) }} · {{ time(data.booking.session.start) }} · {{ data.booking.session.title }}</p></div>
      <span class="badge" :class="data.booking.status">{{ statuses[data.booking.status] }}</span>
    </div>
    <p>{{ kinds[data.booking.session.kind] }} · {{ data.booking.session.location }}</p>
    <FormFeedback :error="error" :notice="notice" />
    <CorrectionHistory :items="data.booking.corrections" />
    <WalletSummary v-if="updatedWallets" :wallets="updatedWallets" />
    <button v-if="session?.features?.corrections_enabled && data.booking.status !== 'booked' && data.booking.status !== 'cancelled' && !correcting" type="button" class="text-button section-link" @click="openCorrection">更正出勤</button>
    <CorrectionForm v-if="correcting && data.booking.status !== 'cancelled'" title="更正出勤结果" :url="`/api/v1/coach/bookings/${data.booking.id}/corrections/`" :fields="{outcome,expected_status:data.booking.status,expected_revision:data.booking.correction_revision}" :impact="impact" :blocked="outcome===data.booking.status || !choices.includes(outcome as 'completed'|'no_show_charged'|'no_show_waived'|'cancelled')" :reload="reloadCorrection" @saved="corrected" @cancel="correcting=false"><template #default="{locked}"><Field label="正确出勤结果"><select v-model="outcome" :disabled="locked"><option v-for="choice in choices" :key="choice" :value="choice">{{ statuses[choice] }}</option></select></Field></template></CorrectionForm>
    <section v-if="data.booking.status === 'booked'" class="surface attendance-panel desk-section">
      <div class="desk-head"><h2>确认出勤</h2></div>
      <p v-if="!data.booking.can_finish">课程尚未开始，开始后可确认完课或缺席。</p>
      <div class="actions">
        <button class="button primary" :disabled="busy || !data.booking.can_finish" @click="finish('completed')">确认完课 · 扣1次</button>
        <button class="button secondary" :disabled="busy || !data.booking.can_finish" @click="finish('no_show_charged')">缺席并消课</button>
        <button class="button secondary" :disabled="busy || !data.booking.can_finish" @click="finish('no_show_waived')">缺席免消课</button>
      </div>
      <button class="text-button danger" @click="cancelPrompt = true">取消这笔预约</button>
      <div v-if="cancelPrompt" class="confirm-inline">
        <p>取消{{ data.student.name }}的这笔预约，并释放预占课时？</p>
        <div class="actions"><button class="button danger-button" :disabled="busy" @click="cancel">确认取消</button><button class="button secondary" @click="cancelPrompt = false">返回</button></div>
      </div>
    </section>
    <section v-if="data.booking.status !== 'completed' && data.record" class="surface section desk-section"><h2>原课上记录（只读）</h2><p class="hint">出勤结果已更正，原内容保留供回看。</p><p class="record-text">{{ data.record.note }}</p><ExerciseEditor v-model="rows" readonly /></section>
    <RescheduleBooking v-if="data.booking.status === 'booked'" :booking="data.booking" role="coach" @changed="refresh" />
    <section v-if="data.booking.status === 'completed'" class="surface form-surface section desk-section">
      <div class="desk-head"><h2>这节课的记录</h2></div>
      <form class="stack-form" @submit.prevent="save">
        <Field label="实际训练 / 课后总结（选填）"><textarea v-model="note" rows="4" maxlength="4000" /></Field>
        <details class="secondary-section"><summary>详细动作（选填）</summary><ExerciseEditor v-model="rows" /></details>
        <button class="button primary" :disabled="busy">保存记录</button>
      </form>
    </section>
    <details v-if="data.booking.status !== 'cancelled'" class="secondary-section" @toggle="planOpened ||= ($event.currentTarget as HTMLDetailsElement).open">
      <summary>布置课后练习</summary>
      <CreatePlan v-if="planOpened" :student-id="data.student.id" :booking-id="data.booking.id" :initial-exercises="data.record?.exercises" />
    </details>
    <RouterLink class="text-link section-link" :to="`/coach/students/${data.student.id}/`">查看学员课包与历史</RouterLink>
  </template>
</template>
