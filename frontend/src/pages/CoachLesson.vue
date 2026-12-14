<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import type { LessonResult, Exercise, CorrectionResult } from '../api/types'
import { write } from '../api/client'
import { useResource, useAction } from '../lib/useResource'
import { date, kinds } from '../lib/format'
import Field from '../components/Field.vue'
import FormFeedback from '../components/FormFeedback.vue'
import ResourceState from '../components/ResourceState.vue'
import ExerciseEditor from '../components/ExerciseEditor.vue'
import CorrectionForm from '../components/CorrectionForm.vue'
import CorrectionHistory from '../components/CorrectionHistory.vue'
import WalletSummary from '../components/WalletSummary.vue'
import { session } from '../state/session'
const route=useRoute(),note=ref(''),rows=ref<Exercise[]>([])
const {data,error:loadError,loading,refresh}=useResource<LessonResult>(() => `/api/v1/coach/lessons/${route.params.id}/`)
const {busy,error,notice,run}=useAction()
const voiding=ref(false)
async function reloadCorrection(){await refresh();if(loadError.value)throw loadError.value}
async function corrected(result:CorrectionResult){
  if('occurred_on' in result.target)data.value={lesson:result.target,wallets:result.wallets}
  voiding.value=false;notice.value='这次记课已作废，已恢复1次课时。'
  await refresh()
}
let initialized=false
watch(data,value => { if(value && !initialized){note.value=value.lesson.note;rows.value=structuredClone(value.lesson.exercises);initialized=true} })
async function save(){const result=await run(() => write<LessonResult>(`/api/v1/coach/lessons/${route.params.id}/`,{note:note.value,exercises:rows.value},'PATCH'),'记录已保存，课时没有再次扣除。');if(result)data.value=result}
</script>
<template><RouterLink class="back-link" to="/coach/lessons/">返回课程记录</RouterLink><ResourceState :error="loadError" :loading="loading" @retry="refresh" /><template v-if="data"><div class="desk-title"><h1>{{ data.lesson.student.name }}的这节课</h1></div><p>{{ date(data.lesson.occurred_on) }} · {{ kinds[data.lesson.kind] }} · {{ data.lesson.status==='voided'?'已作废，课时已恢复':'已记课并消耗1次' }}</p><section class="desk-section form-surface"><div class="desk-head"><h2>课程内容</h2></div><form class="stack-form" @submit.prevent="save"><Field label="训练内容与课后总结（选填）"><textarea v-model="note" rows="5" maxlength="4000" :readonly="data.lesson.status==='voided'" placeholder="写一句，也是一份记录。" /></Field><details class="secondary-section"><summary>详细动作（选填）</summary><ExerciseEditor v-model="rows" :readonly="data.lesson.status==='voided'" /></details><FormFeedback :error="error" :notice="notice" /><button v-if="data.lesson.status==='active'" class="button primary" :disabled="busy">{{ busy ? '正在保存…' : '保存文字与动作' }}</button></form><CorrectionHistory :items="data.lesson.corrections" /><WalletSummary v-if="data.lesson.status==='voided'" :wallets="data.wallets" /><RouterLink v-if="data.lesson.status==='voided'" class="button secondary section-link" :to="`/coach/lessons/new/?student=${data.lesson.student.id}`">重新记一节</RouterLink><button v-if="session?.features?.corrections_enabled && data.lesson.status==='active' && !voiding" class="text-button danger section-link" type="button" @click="voiding=true">作废这次记课</button><CorrectionForm v-if="voiding && data.lesson.status==='active'" title="作废这次记课" :url="`/api/v1/coach/lessons/${data.lesson.id}/void/`" :fields="{}" :impact="1" :wallet="data.wallets.find(item=>item.kind===data?.lesson.kind)" :reload="reloadCorrection" @saved="corrected" @cancel="voiding=false"><p>{{ data.lesson.student.name }} · {{ date(data.lesson.occurred_on) }} · {{ kinds[data.lesson.kind] }}</p></CorrectionForm><RouterLink class="text-link section-link" :to="`/coach/students/${data.lesson.student.id}/`">查看学员课包与历史</RouterLink></section></template></template>
