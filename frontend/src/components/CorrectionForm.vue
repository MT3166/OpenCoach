<script setup lang="ts">
import { ref, shallowRef } from 'vue'
import type { CorrectionResult, Wallet } from '../api/types'
import { write } from '../api/client'
import { useAction } from '../lib/useResource'
import Field from './Field.vue'
import FormFeedback from './FormFeedback.vue'
const props=defineProps<{ title:string; url:string; fields:Record<string,string|number>; impact:number; wallet?:Wallet; blocked?:boolean; reload:()=>Promise<void> }>()
const emit=defineEmits<{ saved:[CorrectionResult]; cancel:[]; locked:[boolean] }>()
const reason=ref('')
const attempt=shallowRef<{url:string;body:Record<string,string|number>} | null>(null)
const {busy,error,notice,run}=useAction()
async function submit() {
  if (!attempt.value) {
    attempt.value={url:props.url,body:{...props.fields,reason:reason.value.trim(),operation_key:crypto.randomUUID()}}
    emit('locked',true)
  }
  const request=attempt.value
  const result=await run(()=>write<CorrectionResult>(request.url,request.body))
  if(result) emit('saved',result)
}
async function recheck() {
  const checked=await run(async()=>{await props.reload(); return true},'已刷新，请核对更正历史与当前结果，再决定是否提交。')
  if(checked){attempt.value=null;emit('locked',false)}
}
</script>
<template><form class="stack-form confirm-inline correction-form" @submit.prevent="submit"><h3>{{title}}</h3><slot :locked="!!attempt || busy" /><p class="balance-note">{{impact>0?`恢复${impact}次`:impact<0?`扣${Math.abs(impact)}次`:'课时不变'}}<template v-if="wallet"> · 预计剩余{{wallet.remaining+impact}}次</template></p><p class="hint">提交时会核对到期日、预占和最新记录。恢复课时沿用原课包到期日；原记录与更正原因都会保留。</p><Field label="更正原因（教练和学员可见）" :errors="error?.fields.reason"><textarea v-model="reason" rows="2" required maxlength="500" :disabled="!!attempt || busy" /></Field><FormFeedback :error="error" :notice="notice" /><p v-if="attempt && error" class="hint">结果未确认时请重试这次提交；需要修改内容，请先核对最新记录。</p><div class="actions"><button class="button primary" :disabled="busy || (!attempt && (blocked || !reason.trim()))">{{busy?'正在提交…':attempt?'重试这次更正':'确认更正'}}</button><button v-if="attempt && error" type="button" class="button secondary" :disabled="busy" @click="recheck">核对最新记录</button><button v-if="!attempt" type="button" class="button secondary" :disabled="busy" @click="emit('cancel')">取消更正</button></div></form></template>
