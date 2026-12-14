<script setup lang="ts">
import type { Credit } from '../api/types'
import { date,kinds } from '../lib/format'
import CorrectionHistory from './CorrectionHistory.vue'
defineProps<{items:Credit[];canCorrect?:boolean}>()
defineEmits<{correct:[Credit]}>()
</script>
<template><div class="ledger"><div v-for="entry in items" :key="`${entry.source}:${entry.id}`" class="ledger-row"><div class="grow"><h3>{{entry.title}}</h3><p>{{kinds[entry.kind]}} · {{date(entry.created_at)}}</p><p v-if="entry.entry_type==='purchase'" class="hint">{{entry.expires_on ? `${date(entry.expires_on)}到期` : '长期有效'}}</p><p v-if="entry.entry_type==='purchase' && entry.corrections.length" class="hint">原录入{{entry.units}}次 · 更正后{{entry.effective_units}}次</p><CorrectionHistory v-if="entry.source==='correction'" :items="entry.corrections" /><button v-if="canCorrect && entry.entry_type==='purchase'" class="text-button" type="button" @click="$emit('correct',entry)">更正次数</button></div><div class="ledger-amount"><strong :class="{positive:entry.delta>0}">{{entry.delta>0?'+':entry.delta<0?'−':''}}{{Math.abs(entry.delta)}} 次</strong><p v-if="entry.delta===0" class="hint">{{entry.corrections[0]?.balance_change===-1?'本次扣1次，扣课已单列':'课时不变'}}</p></div></div><p v-if="!items.length" class="empty-note">还没有课时流水。</p></div></template>
