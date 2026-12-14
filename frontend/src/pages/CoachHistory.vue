<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import type { Lesson, Page } from '../api/types'
import { useResource } from '../lib/useResource'
import LessonList from '../components/LessonList.vue'
import Pagination from '../components/Pagination.vue'
import ResourceState from '../components/ResourceState.vue'
const route=useRoute(),page=ref(1),includeVoided=ref(false)
watch(includeVoided,()=>{page.value=1})
const {data,error,loading,refresh}=useResource<Page<Lesson>>(() => `/api/v1/coach/lessons/?page=${page.value}&include_voided=${includeVoided.value?1:0}${route.query.student_id?`&student_id=${encodeURIComponent(String(route.query.student_id))}`:''}${route.query.day?`&day=${encodeURIComponent(String(route.query.day))}`:''}${route.query.kind?`&kind=${encodeURIComponent(String(route.query.kind))}`:''}`)
</script>
<template><div class="desk-title"><h1>课程记录</h1><RouterLink to="/coach/lessons/new/">记一节课</RouterLink></div><p>直接记课与预约课程，一起回看。</p><label class="history-filter"><input v-model="includeVoided" type="checkbox" />含作废记录</label><ResourceState :error="error" :loading="loading" @retry="refresh" /><section v-if="data" class="desk-section"><div class="desk-head"><h2>历史课程</h2></div><LessonList :items="data.items" coach /></section><Pagination v-if="data" :page="page" :page-size="data.pagination.page_size" :total="data.pagination.total" @change="page=$event" /></template>
