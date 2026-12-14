<script setup lang="ts">
import {ref,watch} from 'vue'
import type {Lesson,Plan,Page} from '../api/types'
import {useResource} from '../lib/useResource'
import {date} from '../lib/format'
import LessonList from '../components/LessonList.vue'
import ResourceState from '../components/ResourceState.vue'
import Pagination from '../components/Pagination.vue'
import TrainingSummaryCard from '../components/TrainingSummaryCard.vue'
const page=ref(1),planPage=ref(1),includeVoided=ref(false)
watch(includeVoided,()=>{page.value=1})
const {data,error,loading,refresh}=useResource<Page<Lesson>>(()=>`/api/v1/student/lessons/?page=${page.value}&include_voided=${includeVoided.value?1:0}`)
const plans=useResource<Page<Plan>>(()=>`/api/v1/student/plans/?page=${planPage.value}`)
const labels={pending:'待练习',draft:'已存草稿',submitted:'等待点评',reviewed:'已点评'}
</script>
<template>
  <div class="desk-title"><h1>训练记录</h1></div>
  <p>回看练过的内容和教练的总结。</p>
  <TrainingSummaryCard />
  <label class="void-filter"><input v-model="includeVoided" type="checkbox" />含作废记录</label>
  <ResourceState :error="error" :loading="loading" @retry="refresh" />
  <section v-if="data" class="desk-section"><div class="desk-head"><h2>历史课程</h2></div><LessonList :items="data.items" /></section>
  <Pagination v-if="data" :page="page" :page-size="data.pagination.page_size" :total="data.pagination.total" @change="page=$event" />
  <details v-if="plans.data.value?.pagination.total || plans.loading.value || plans.error.value" class="desk-section secondary-section">
    <summary>教练布置的课后练习</summary>
    <ResourceState :error="plans.error.value" :loading="plans.loading.value" @retry="plans.refresh" />
    <RouterLink v-for="item in plans.data.value?.items" :key="item.id" :to="`/student/plans/${item.id}/`" class="desk-row">
      <div class="grow"><strong>{{ item.title }}</strong><p>{{ date(item.due_date) }}前完成</p></div>
      <span class="badge">{{ labels[item.status] }}</span>
    </RouterLink>
    <Pagination v-if="plans.data.value" :page="planPage" :page-size="plans.data.value.pagination.page_size" :total="plans.data.value.pagination.total" @change="planPage=$event" />
  </details>
</template>
