<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import type { Student, StudentDetail, Page } from '../api/types'
import { useResource } from '../lib/useResource'
import Field from './Field.vue'
const selected = defineModel<number | null>({ required:true })
defineProps<{ disabled?: boolean; duplicateOf?: number }>()
const query = ref('')
const selectedStudent = ref<Student | null>(null)
const detail = useResource<StudentDetail>(() => selected.value && selected.value !== selectedStudent.value?.id
  ? `/api/v1/coach/students/${selected.value}/` : '')
const { data, error, loading, refresh } = useResource<Page<Student>>(() => `/api/v1/coach/students/?page_size=100&q=${encodeURIComponent(query.value)}`)
const options = computed(() => {
  const items = [...(data.value?.items || [])]
  if (selectedStudent.value && !items.some(item => item.id === selectedStudent.value?.id)) items.unshift(selectedStudent.value)
  return items
})
watch(selected, id => {
  selectedStudent.value = data.value?.items.find(item => item.id === id) ?? null
}, { flush: 'sync' })
watch(detail.data, value => {
  if (value?.student.id === selected.value) selectedStudent.value = value.student
})
</script>
<template>
  <div class="student-select">
    <Field label="查找学员">
      <input v-model="query" :disabled="disabled" type="search" placeholder="输入姓名筛选" @keydown.enter.prevent />
    </Field>
    <Field label="学员">
      <select v-model="selected" :disabled="disabled" :aria-invalid="!!duplicateOf" required>
        <option :value="null" disabled>{{ loading ? '查找中…' : '选择学员' }}</option>
        <option v-for="item in options" :key="item.id" :value="item.id">{{ item.name }} · {{ item.id }}</option>
      </select>
    </Field>
    <p v-if="duplicateOf" class="field-error" role="alert">与第 {{ duplicateOf }} 位学员重复，请更换或移除。</p>
    <p v-if="error" role="alert" class="field-error">{{ error.message }} <button type="button" class="text-button" @click="refresh">重试</button></p>
    <p v-else-if="data && !data.items.length" class="hint">没有匹配的学员</p>
    <p v-else-if="data && data.pagination.total > data.items.length" class="hint">仅显示前 100 名，请输入更完整的姓名。</p>
  </div>
</template>

<style scoped>
.student-select { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr); gap: 10px; }
.student-select p { grid-column: 1 / -1; }
</style>
