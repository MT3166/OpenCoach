<script setup lang="ts">
import type { BookingStatus, CorrectionEvent } from '../api/types'
import { date, statuses } from '../lib/format'
defineProps<{items:CorrectionEvent[]}>()
function label(status:string){return statuses[status as BookingStatus] || status}
</script>
<template><div v-if="items.length" class="correction-history"><h3>更正记录</h3><div v-for="item in items" :key="item.id" class="correction-event"><p v-if="item.action==='purchase_units'">{{item.before_units}}次 → {{item.after_units}}次</p><p v-else-if="item.action==='booking_outcome'">{{label(item.before_status)}} → {{label(item.after_status)}}</p><p v-else>这次记课已作废，恢复1次课时。</p><p class="record-text">{{item.reason}}</p><small>{{date(item.created_at,{year:'numeric',hour:'2-digit',minute:'2-digit'})}} · {{item.actor_name}}</small></div></div></template>
