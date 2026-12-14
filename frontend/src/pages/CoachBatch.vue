<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { Kind, BatchResult } from '../api/types'
import { write } from '../api/client'
import { useAction } from '../lib/useResource'
import { today, kinds } from '../lib/format'
import StudentSelect from '../components/StudentSelect.vue'
import Field from '../components/Field.vue'
import FormFeedback from '../components/FormFeedback.vue'
import WalletSummary from '../components/WalletSummary.vue'

function newRow() {
  return { key: crypto.randomUUID(), student_id: null as number | null, note: '' }
}
const kind = ref<Kind>('group')
const occurred = ref(today())
const rows = ref([newRow()])
const result = ref<BatchResult | null>(null)
const { busy, error, run } = useAction()
const duplicateRows = computed(() => {
  const first = new Map<number, number>()
  return rows.value.map((row, index) => {
    if (!row.student_id) return
    const previous = first.get(row.student_id)
    if (previous) return previous
    first.set(row.student_id, index + 1)
  })
})
const attempted = ref(false)
const payload = computed(() => ({
  kind: kind.value, occurred_on: occurred.value, operation_key: crypto.randomUUID(),
  items: rows.value.map(row => ({
    student_id: row.student_id, note: row.note, operation_key: crypto.randomUUID(), exercises: [],
  })),
}))
watch(payload, () => { error.value = null })
async function save() {
  attempted.value = true
  if (duplicateRows.value.some(Boolean)) return
  const saved = await run(() => write<BatchResult>('/api/v1/coach/lessons/batch/', payload.value))
  if (saved) result.value = saved
}
function reset() {
  result.value = null
  attempted.value = false
  rows.value = [newRow()]
}
</script>

<template>
  <RouterLink class="back-link" to="/coach/">返回记课</RouterLink>
  <div class="desk-title"><h1>批量记课</h1><span>{{ rows.length }} 位学员</span></div>
  <section v-if="result" class="desk-section">
    <div class="desk-head"><h2>已为 {{ result.items.length }} 位学员记课</h2></div>
    <div v-for="item in result.items" :key="item.id" class="batch-result">
      <h3>{{ item.student.name }} · {{ kinds[item.kind] }}</h3>
      <WalletSummary :wallets="result.wallets.find(row => row.student_id === item.student.id)?.wallets || []" />
    </div>
    <div class="actions">
      <RouterLink class="button primary" to="/coach/lessons/">查看上课记录</RouterLink>
      <button class="button secondary" @click="reset">继续记另一批</button>
    </div>
  </section>
  <form v-else class="stack-form" @submit.prevent="save">
    <div class="surface form-grid">
      <Field label="课包类型"><select v-model="kind" :disabled="busy"><option value="group">小班课</option><option value="private">一对一私教</option></select></Field>
      <Field label="上课日期"><input v-model="occurred" :disabled="busy" type="date" :max="today()" required /></Field>
    </div>
    <fieldset v-for="(row, index) in rows" :key="row.key" class="surface batch-item" :disabled="busy" :aria-label="`学员 ${index + 1}`">
      <div class="desk-head">
        <h2>学员 {{ index + 1 }}</h2>
        <button v-if="rows.length > 1" class="text-button danger" type="button" @click="rows.splice(index, 1)">移除此学员</button>
      </div>
      <StudentSelect v-model="row.student_id" :disabled="busy" :duplicate-of="duplicateRows[index]" />
      <Field label="训练记录（选填）"><textarea v-model="row.note" maxlength="4000" rows="2" /></Field>
    </fieldset>
    <FormFeedback :error="error" />
    <p v-if="attempted && duplicateRows.some(Boolean)" class="feedback error" role="alert">有学员重复，请检查标红的学员。本次未扣课。</p>
    <button class="button secondary" type="button" :disabled="busy || rows.length >= 100" @click="rows.push(newRow())">再加一位学员</button>
    <button class="button primary" :disabled="busy || rows.some(row => !row.student_id)">{{ busy ? '正在整批保存…' : `确认记课 · ${rows.length} 人各扣1次` }}</button>
    <p class="hint">所有学员都能扣课时才会保存。已有预约请从预约中确认。</p>
  </form>
</template>

<style scoped>
.batch-item { padding: 8px 14px 16px; border: 0; }
.batch-item .desk-head .danger { color: #993923; }
.batch-result { padding-top: 14px; border-top: 1px solid var(--line); }
</style>
