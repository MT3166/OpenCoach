<script setup lang="ts">
import EmptyIllustration from '../components/EmptyIllustration.vue'
import { computed } from 'vue'
import type { MuscleGroup, StudentDashboard } from '../api/types'
import { useResource } from '../lib/useResource'
import { date, time, kinds, muscles } from '../lib/format'
import Icon from '../components/Icon.vue'
import MuscleMap from '../components/MuscleMap.vue'
import LessonList from '../components/LessonList.vue'
import ResourceState from '../components/ResourceState.vue'

const { data, error, loading, refresh } = useResource<StudentDashboard>(() => '/api/v1/student/dashboard/')
const next = computed(() => data.value?.upcoming[0]?.session)
const weekdays = computed(() => {
  const week = data.value?.week
  if (!week) return []
  const monday = Date.parse(`${week.week_start}T00:00:00Z`)
  return Array.from('一二三四五六日', (label, index) => {
    const day = new Date(monday + index * 86400000).toISOString().slice(0, 10)
    return { label, day, trained: week.dates.includes(day), today: day === data.value?.today }
  })
})
const trained = computed(() => {
  const counts = data.value?.week.muscle_days
  if (!counts) return []
  return (Object.keys(muscles) as MuscleGroup[]).filter(key => counts[key] > 0)
    .sort((first, second) => counts[second] - counts[first])
})
</script>

<template>
  <ResourceState :error="error" :loading="loading && !data" @retry="refresh" />
  <template v-if="data">
    <div class="desk-title"><h1>{{ data.student.name }}，你好</h1><RouterLink to="/student/bookings/">我的预约 <Icon name="next" /></RouterLink></div>
    <section class="spotlight">
      <RouterLink v-if="next" to="/student/bookings/" class="next-lesson">
        <div class="spot-top">{{ Date.parse(next.start) <= Date.now() ? '正在上课' : '下一节课' }} · {{ date(next.start, { weekday: 'short' }) }}<Icon name="arrow" /></div>
        <div class="spot-time">{{ time(next.start) }} <span>至 {{ time(next.end) }}</span></div>
        <h2>{{ next.title }}</h2><p>{{ kinds[next.kind] }} · {{ next.location }}</p>
      </RouterLink>
      <div v-else class="next-lesson empty-lesson"><EmptyIllustration scene="booking" /><h2>下一节课还没约</h2></div>
      <div class="spot-actions"><RouterLink class="highlight-action" to="/student/sessions/"><Icon name="calendar" />{{ next ? '继续约课' : '去约课' }}</RouterLink></div>
    </section>
    <section class="desk-section progress-week">
      <div class="desk-head"><h2>本周训练</h2><RouterLink to="/student/training/?period=current">训练详情 <Icon name="next" /></RouterLink></div>
      <p class="progress-total"><b>{{ data.week.training_days }}</b> 天训练 · <b>{{ data.week.lesson_count }}</b> 节课</p>
      <div class="day-strip">
        <div v-for="item in weekdays" :key="item.day" :class="{ trained: item.trained, today: item.today }" :aria-current="item.today ? 'date' : undefined" :aria-label="`${date(item.day)}，${item.trained ? '已训练' : '暂无记录'}`">
          周{{ item.label }}<span><Icon v-if="item.trained" name="check" /><template v-else>{{ Number(item.day.slice(-2)) }}</template></span>
        </div>
      </div>
      <div v-if="trained.length" class="weekly-focus">
        <MuscleMap :days="data.week.muscle_days" />
        <div><h3>练过的部位</h3><p v-for="key in trained" :key="key">{{ muscles[key] }} <strong>{{ data.week.muscle_days[key] }} 天</strong></p></div>
      </div>
      <p v-else class="desk-empty">{{ data.week.lesson_count ? '本周课程已记录，暂时没有可识别的训练部位。' : '本周还没有课程记录。' }}</p>
    </section>
    <section v-if="data.latest_feedback || data.plans.length" class="desk-section">
      <div class="desk-head"><h2>课后指导</h2></div>
      <RouterLink v-if="data.latest_feedback" :to="`/student/plans/${data.latest_feedback.plan_id}/`" class="desk-row">
        <div class="grow"><strong>教练点评 · {{ data.latest_feedback.title }}</strong><p class="feedback-preview">{{ data.latest_feedback.feedback }}</p></div><Icon name="next" />
      </RouterLink>
      <RouterLink v-for="plan in data.plans" :key="plan.id" class="desk-row" :to="`/student/plans/${plan.id}/`">
        <div class="grow"><strong>{{ plan.title }}</strong><p>{{ date(plan.due_date) }}前完成</p></div><span class="row-action">{{ plan.status === 'draft' ? '继续填写' : '去练习' }}</span>
      </RouterLink>
    </section>
    <section class="desk-section">
      <div class="desk-head"><h2>我的课包</h2><RouterLink to="/student/profile/">查看账目 <Icon name="next" /></RouterLink></div>
      <RouterLink v-for="wallet in data.wallets" :key="wallet.kind" class="desk-row" to="/student/profile/">
        <div class="grow"><strong>{{ wallet.label }}</strong><p v-if="wallet.expiring.length" class="due">{{ date(wallet.expiring[0].expires_on) }} 有课时到期</p><p v-else>已预约 {{ wallet.reserved }} 次</p></div>
        <span>可约 <strong>{{ wallet.available }}</strong> 次</span><Icon name="next" />
      </RouterLink>
    </section>
    <section class="desk-section">
      <div class="desk-head"><h2>最近训练</h2><RouterLink to="/student/training/">全部记录 <Icon name="next" /></RouterLink></div>
      <LessonList :items="data.recent_lessons" />
    </section>
  </template>
</template>
