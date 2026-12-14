<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { Tab as VanTab, Tabs as VanTabs } from 'vant'
import 'vant/es/tabs/style/index'
import type { MuscleGroup, TrainingSummary } from '../api/types'
import { date, muscles } from '../lib/format'
import { useResource } from '../lib/useResource'
import MuscleMap from './MuscleMap.vue'
import ResourceState from './ResourceState.vue'

const periods = [{ id: 'previous', label: '上周' }, { id: 'current', label: '本周' }] as const
const active = ref<(typeof periods)[number]['id']>(useRoute().query.period === 'current' ? 'current' : 'previous')
const { data, error, loading, refresh } = useResource<TrainingSummary>(
  () => `/api/v1/student/training-summary/?period=${active.value}`,
)

const groups = (Object.keys(muscles) as MuscleGroup[]).map(id => ({ id, label: muscles[id] }))
const regions = computed(() => groups
  .map(group => ({ ...group, days: data.value?.muscle_days[group.id] ?? 0 }))
  .sort((first, second) => second.days - first.days))
const hasMuscleData = computed(() => regions.value.some(region => region.days > 0))
const dateRange = computed(() => {
  if (!data.value) return ''
  const { week_start, week_end } = data.value
  const crossesYear = week_start.slice(0, 4) !== week_end.slice(0, 4)
  return `${date(week_start, { year: crossesYear ? 'numeric' : undefined })} – ${date(week_end, { year: crossesYear ? 'numeric' : undefined })}`
})

function moveTab(event: KeyboardEvent) {
  const tab = (event.target as HTMLElement).closest<HTMLElement>('[role="tab"]')
  if (!tab) return
  const tabs = Array.from(tab.parentElement?.querySelectorAll<HTMLElement>('[role="tab"]') ?? [])
  const current = tabs.indexOf(tab)
  const last = tabs.length - 1
  const next = { ArrowLeft: current === 0 ? last : current - 1,
    ArrowRight: current === last ? 0 : current + 1, Home: 0, End: last }[event.key]
  if (next === undefined) return
  event.preventDefault()
  tabs[next]?.click()
  tabs[next]?.focus()
}
</script>

<template>
  <section class="desk-section training-summary" aria-labelledby="training-summary-title">
    <div class="desk-head"><h2 id="training-summary-title">训练周总结</h2></div>
    <VanTabs v-model:active="active" color="var(--forest)" background="transparent"
      title-active-color="var(--forest)" title-inactive-color="var(--muted)" :duration="0" @keydown="moveTab">
      <VanTab v-for="period in periods" :key="period.id" :name="period.id" :title="period.label">
        <div v-if="active === period.id" class="week-content" :aria-busy="loading">
          <ResourceState :loading="loading" :error="error" @retry="refresh" />
          <template v-if="data">
            <div class="week-period">
              <p>{{ dateRange }}</p>
              <span v-if="data.in_progress" class="week-progress">进行中</span>
            </div>
            <p v-if="!data.lesson_count" class="week-empty">{{ period.label }}还没有已记录的课程。</p>
            <template v-else>
              <dl class="week-metrics">
                <div><dt>课程</dt><dd>{{ data.lesson_count }}<small> 节</small></dd></div>
                <div><dt>训练天数</dt><dd>{{ data.training_days }}<small> 天</small></dd></div>
                <div><dt>有动作记录</dt><dd>{{ data.lessons_with_exercises }}<small> 节</small></dd></div>
              </dl>
              <div v-if="hasMuscleData" class="week-details">
                <MuscleMap :days="data.muscle_days" />
                <div>
                  <h3>各部位训练天数</h3>
                  <dl class="region-days">
                    <div v-for="region in regions" :key="region.id">
                      <dt><i :style="{ background: `var(--heat-${Math.min(3, region.days)})` }" aria-hidden="true" />{{ region.label }}</dt>
                      <dd>{{ region.days ? `${region.days} 天` : '无记录' }}</dd>
                    </div>
                  </dl>
                </div>
              </div>
              <p v-else class="week-empty">{{ period.label }}暂未记录可识别的训练部位。</p>
              <p v-if="hasMuscleData || data.unmapped_exercises" class="week-note">
                <span v-if="hasMuscleData">按教练录入的动作统计，同一部位每天最多计 1 天。</span>
                <span v-if="data.unmapped_exercises">{{ data.unmapped_exercises }} 条动作未归类。</span>
              </p>
              <a v-if="hasMuscleData" class="asset-credit" href="/static/licenses/react-body-highlighter.txt">肌肉图授权</a>
            </template>
          </template>
        </div>
      </VanTab>
    </VanTabs>
  </section>
</template>

<style scoped>
.training-summary {
  --van-tabs-line-height: 44px;
  margin-bottom: 14px;
}
.training-summary :deep(.van-tabs__wrap) { margin-top: 6px; box-shadow: inset 0 -1px var(--line); }
.training-summary :deep(.van-tab:focus-visible) { outline: 2px solid var(--forest); outline-offset: -3px; }
.week-content { padding-top: 12px; }
.week-period { display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap; font-size: .875rem; }
.week-progress { color: var(--forest); font-size: .75rem; font-weight: 600; }
.week-metrics, .region-days { margin: 0; font-variant-numeric: tabular-nums; }
.week-metrics { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin-top: 10px; gap: 6px; }
.week-metrics dt { font-size: .75rem; color: var(--muted); }
.week-metrics dd { margin: 0; color: var(--ink); font-size: 1.15rem; font-weight: 650; }
.week-metrics small { font-size: .75rem; font-weight: 400; }
.week-details { display: grid; gap: 12px; margin-top: 12px; }
.region-days { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 12px; }
.region-days > div { display: flex; align-items: baseline; justify-content: space-between; gap: 4px; padding: 5px 0; border-bottom: 1px solid var(--line); font-size: .8rem; }
.region-days dt { display: flex; align-items: center; gap: 4px; white-space: nowrap; }
.region-days dd { margin: 0; white-space: nowrap; }
.region-days i { width: 9px; height: 9px; flex: none; border: 1px solid #56655e; border-radius: 2px; }
.week-empty, .week-note { margin-top: 10px; font-size: .8125rem; color: var(--muted); }
.week-note span + span::before { content: ' '; white-space: pre; }
.asset-credit { display: inline-flex; align-items: center; min-height: 44px; font-size: .75rem; color: var(--forest); text-decoration: underline; text-underline-offset: 3px; }
@media (min-width: 600px) {
  .training-summary { padding: 20px; }
  .week-details { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 18px; }
  .region-days { grid-template-columns: 1fr; }
}
</style>
