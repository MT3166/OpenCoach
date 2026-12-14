<script setup lang="ts">
import { ref, watch } from 'vue'
import type { Student, Page } from '../api/types'
import { useResource } from '../lib/useResource'
import Icon from './Icon.vue'
import ResourceState from './ResourceState.vue'
import Pagination from './Pagination.vue'

defineProps<{ recent: Student[]; selected?: Student }>()
const emit = defineEmits<{ select: [student: Student] }>()
const query = ref('')
const page = ref(1)
const browsing = ref(false)
watch(query, () => { page.value = 1 })
const { data, loading, error, refresh } = useResource<Page<Student>>(() =>
  browsing.value ? `/api/v1/coach/students/?page_size=8&page=${page.value}&q=${encodeURIComponent(query.value.trim())}` : '',
)
function select(student: Student) {
  browsing.value = false
  query.value = ''
  page.value = 1
  emit('select', student)
}
</script>

<template>
  <div class="quick-picker">
    <div class="desk-head">
      <h2>学员</h2>
      <button v-if="browsing" type="button" @click="browsing = false; query = ''">收起名单</button>
    </div>
    <button v-if="selected && !browsing" type="button" class="desk-row picked-student" @click="browsing = true">
      <strong class="grow">{{ selected.name }}</strong>更换 <Icon name="next" />
    </button>
    <template v-else>
      <label class="lookup"><Icon name="search" /><input v-model="query" aria-label="查找学员" type="search" placeholder="搜索学员姓名" @focus="browsing = true" @input="browsing = true" @keydown.enter.prevent /></label>
      <div v-if="!browsing && recent.length" class="recent-picks">
        <span>最近上课</span>
        <button v-for="item in recent.slice(0, 5)" :key="item.id" type="button" @click="select(item)">{{ item.name }}</button>
      </div>
      <button v-else-if="!browsing" type="button" class="inline-action" @click="browsing = true">全部学员 <Icon name="next" /></button>
    </template>
    <template v-if="browsing">
      <ResourceState :error="error" :loading="loading" @retry="refresh" />
      <template v-if="data">
        <button v-for="item in data.items" :key="item.id" class="desk-row" type="button" @click="select(item)">
          <strong class="grow">{{ item.name }}</strong><span>学员编号 {{ item.id }}</span><Icon name="next" />
        </button>
        <p v-if="!data.items.length" class="desk-empty">没有找到学员。<RouterLink to="/coach/students/">前往学员管理</RouterLink></p>
        <Pagination :page="page" :total="data.pagination.total" :page-size="data.pagination.page_size" @change="page = $event" />
      </template>
    </template>
  </div>
</template>
