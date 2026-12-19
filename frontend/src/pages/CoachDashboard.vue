<script setup lang="ts">
import EmptyIllustration from '../components/EmptyIllustration.vue'
import type { CoachDashboard } from '../api/types'
import { useResource } from '../lib/useResource'
import { date, time, kinds } from '../lib/format'
import Icon from '../components/Icon.vue'
import LessonList from '../components/LessonList.vue'
import ResourceState from '../components/ResourceState.vue'

const { data, error, loading, refresh } = useResource<CoachDashboard>(() => '/api/v1/coach/dashboard/')
</script>

<template>
  <div class="desk-title">
    <h1>今天的课</h1>
    <span v-if="data">{{ date(data.today, { weekday: 'long' }) }}</span>
  </div>
  <ResourceState :error="error" :loading="loading && !data" @retry="refresh" />
  <template v-if="data">
    <section class="spotlight">
      <RouterLink v-if="data.next_session" :to="`/coach/sessions/${data.next_session.id}/`" class="next-lesson">
        <div class="spot-top">下一节课 · {{ date(data.next_session.start, { weekday: 'short' }) }}<Icon name="arrow" /></div>
        <div class="spot-time">{{ time(data.next_session.start) }} <span>至 {{ time(data.next_session.end) }}</span></div>
        <h2>{{ data.next_session.title }}</h2>
        <p>{{ data.next_session.student_names.join('、') || '暂无学员预约' }} · {{ data.next_session.location }}</p>
      </RouterLink>
      <div v-else class="next-lesson empty-lesson"><EmptyIllustration scene="schedule" />
        <div class="spot-top">下一节课</div>
        <h2>还没有后续排课</h2>
        <RouterLink to="/coach/sessions/" class="inline-action">去排课 <Icon name="arrow" /></RouterLink>
      </div>
      <div class="spot-actions">
        <RouterLink class="highlight-action" to="/coach/lessons/new/"><Icon name="plus" />记一节课</RouterLink>
        <RouterLink to="/coach/lessons/batch/">批量记课</RouterLink>
      </div>
    </section>
    <div class="desk-stats">
      <RouterLink to="/coach/lessons/"><strong>{{ data.recorded_today }}</strong>今日已记</RouterLink>
      <RouterLink to="/coach/bookings/?status=booked"><strong>{{ data.unconfirmed_count }}</strong>待确认</RouterLink>
      <RouterLink to="/coach/students/"><strong>{{ data.student_count }}</strong>学员</RouterLink>
    </div>
    <section v-if="data.unconfirmed_count" class="desk-section">
      <div class="desk-head"><h2>待确认出勤</h2><RouterLink to="/coach/bookings/?status=booked">全部预约 <Icon name="next" /></RouterLink></div>
      <RouterLink v-for="item in data.unconfirmed" :key="item.id" class="desk-row" :to="`/coach/bookings/${item.id}/`">
        <div class="grow"><strong>{{ item.student?.name }} · {{ item.session.title }}</strong><p>{{ date(item.session.start) }} {{ time(item.session.start) }}</p></div>
        <span class="row-action">确认出勤</span>
      </RouterLink>
    </section>
    <section class="desk-section">
      <div class="desk-head"><h2>今日安排</h2><RouterLink to="/coach/sessions/">排课 <Icon name="next" /></RouterLink></div>
      <p v-if="!data.sessions.length" class="desk-empty">今天没有排课，线下课程可直接记课。</p>
      <RouterLink v-for="item in data.sessions" :key="item.id" :to="`/coach/sessions/${item.id}/`" class="desk-row schedule-row" :class="{ upcoming: item.id === data.next_session?.id }">
        <div class="slot-time"><strong>{{ time(item.start) }}</strong><p>{{ time(item.end) }}</p></div>
        <div class="grow"><strong>{{ item.title }}</strong><p>{{ item.student_names.join('、') || '暂无预约' }} · {{ item.location }}</p></div>
        <span>{{ item.occupied }}/{{ item.capacity }} 人</span>
      </RouterLink>
    </section>
    <section v-if="data.expiring.length" class="desk-section">
      <div class="desk-head"><h2>7 天内到期</h2><span>含已预约课时</span></div>
      <RouterLink v-for="(item, index) in data.expiring" :key="index" :to="`/coach/students/${item.student.id}/`" class="desk-row">
        <div class="grow"><strong>{{ item.student.name }}</strong><p>{{ kinds[item.kind] }} · {{ item.units }} 次</p></div>
        <span class="due">{{ item.expires_on === data.today ? '今天' : date(item.expires_on) }}到期</span><Icon name="next" />
      </RouterLink>
    </section>
    <section v-if="data.pending_count" class="desk-section">
      <div class="desk-head"><h2>待点评 · {{ data.pending_count }}</h2><RouterLink to="/coach/plans/">全部练习 <Icon name="next" /></RouterLink></div>
      <RouterLink v-for="item in data.pending" :key="item.submission_id" class="desk-row" :to="`/coach/plans/${item.plan_id}/`">
        <strong class="grow">{{ item.student_name }} · {{ item.title }}</strong><Icon name="next" />
      </RouterLink>
    </section>
    <section class="desk-section">
      <div class="desk-head"><h2>最近记课</h2><RouterLink to="/coach/lessons/">全部记录 <Icon name="next" /></RouterLink></div>
      <LessonList :items="data.recent_lessons" coach />
    </section>
  </template>
</template>
