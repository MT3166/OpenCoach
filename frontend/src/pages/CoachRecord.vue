<script setup lang="ts">
import MuscleIcon from '../components/MuscleIcon.vue'
import { computed, ref, shallowRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Button as VanButton } from 'vant'
import 'vant/es/button/style/index'
import type { Booking, Exercise, Kind, Lesson, LessonResult, LessonShortcuts, MuscleGroup, Page, StudentDetail } from '../api/types'
import { write } from '../api/client'
import { useAction, useResource } from '../lib/useResource'
import { date, time, today, kinds, muscles } from '../lib/format'
import QuickStudentPicker from '../components/QuickStudentPicker.vue'
import FormFeedback from '../components/FormFeedback.vue'
import ResourceState from '../components/ResourceState.vue'
import Icon from '../components/Icon.vue'

const studentId = ref(Number(useRoute().query.student) || null)
const day = ref(today())
const kind = ref<Kind | null>(null)
const note = ref('')
const exercises = ref<Exercise[]>([])
const choosing = ref(false)
const bodyPart = ref<MuscleGroup>('legs')
const separate = ref(false)
const another = ref(false)
const { busy, error, run } = useAction()
const shortcuts = useResource<LessonShortcuts>(() => '/api/v1/coach/lessons/shortcuts/')
const profile = useResource<StudentDetail>(() => studentId.value ? `/api/v1/coach/students/${studentId.value}/` : '')
const history = useResource<Page<Lesson>>(() => studentId.value ? `/api/v1/coach/lessons/?student_id=${studentId.value}&page_size=1` : '')
const known = useResource<Page<Lesson>>(() => studentId.value && kind.value && day.value ? `/api/v1/coach/lessons/?student_id=${studentId.value}&day=${day.value}&kind=${kind.value}&page_size=5` : '')
const bookings = useResource<Page<Booking>>(() => studentId.value && day.value
  ? `/api/v1/coach/bookings/?student_id=${studentId.value}&day=${day.value}&status=booked&page_size=100` : '')
const last = computed(() => history.data.value?.items[0])
const student = computed(() => profile.data.value?.student)
const wallet = computed(() => profile.data.value?.wallets.find(item => item.kind === kind.value))
const matching = computed(() => (bookings.data.value?.items.filter(item => item.session.kind === kind.value) ?? [])
  .sort((first, second) => Number(second.can_finish) - Number(first.can_finish)))
const choices = computed(() => shortcuts.data.value?.groups.find(group => group.id === bodyPart.value)?.exercises ?? [])
const uncertain = computed(() => ['network_error', 'invalid_response'].includes(error.value?.code ?? ''))
type Receipt = { source: 'direct' | 'booking'; id: number; pending: boolean; available?: number; voided?: boolean }
const receipt = ref<Receipt | null>(null)
let operationKey = crypto.randomUUID()
const attemptedDetails = shallowRef<{ note: string; exercises: Exercise[] } | null>(null)

watch(studentId, () => {
  kind.value = null
  exercises.value = []
  choosing.value = false
  note.value = ''
})
watch([studentId, day, kind], () => {
  operationKey = crypto.randomUUID()
  attemptedDetails.value = null
  separate.value = false
  another.value = false
  error.value = null
})
watch([profile.data, bookings.data, history.data], ([detail, reservations, previous]) => {
  if (kind.value || !detail || !reservations || receipt.value) return
  const available = detail.wallets.filter(item => item.available > 0)
  const recentKind = previous?.items[0]?.kind
  const booked = reservations.items.find(item => item.can_finish) ?? reservations.items[0]
  if (booked) kind.value = booked.session.kind
  else if (available.length === 1) kind.value = available[0].kind
  else if (recentKind && available.some(item => item.kind === recentKind)) kind.value = recentKind
})
function toggle(name: string) {
  if (exercises.value.some(item => item.name === name)) {
    exercises.value = exercises.value.filter(item => item.name !== name)
  } else if (exercises.value.length < 50) {
    exercises.value.push({ name, sets: null, reps: null, weight: null, duration: null })
  }
}
function reuse() {
  for (const exercise of last.value?.exercises ?? []) {
    if (exercises.value.length < 50 && !exercises.value.some(item => item.name === exercise.name)) {
      exercises.value.push({ name: exercise.name, sets: null, reps: null, weight: null, duration: null })
    }
  }
}
function next() {
  receipt.value = null
  studentId.value = null
  day.value = today()
  bodyPart.value = 'legs'
  void shortcuts.refresh()
}
async function saveDetails() {
  const saved = receipt.value
  if (!saved?.pending) return
  const booked = saved.source === 'booking'
  const path = booked ? `/api/v1/coach/bookings/${saved.id}/record/` : `/api/v1/coach/lessons/${saved.id}/`
  const result = await run(() => write(path, { note: note.value.trim(), exercises: exercises.value }, booked ? 'PUT' : 'PATCH'))
  if (result) saved.pending = false
}
async function save(booking?: Booking) {
  if (busy.value || receipt.value || !student.value || !kind.value || !bookings.data.value || !day.value) return
  const details = { note: note.value.trim(), exercises: exercises.value }
  if (booking) {
    if (!booking.can_finish) return
    const result = await run(() => write<Booking>(`/api/v1/coach/bookings/${booking.id}/finish/`, { outcome: 'completed' }))
    if (!result) return
    receipt.value = { source: 'booking', id: result.id, pending: !!details.note || details.exercises.length > 0 }
    await saveDetails()
    await profile.refresh()
    receipt.value.available = wallet.value?.available
  } else {
    if (!wallet.value || wallet.value.available < 1 || (matching.value.length && !separate.value) || (!attemptedDetails.value && (known.loading.value || known.error.value || !known.data.value || (known.data.value.pagination.total > 0 && !another.value)))) return
    if (!attemptedDetails.value) attemptedDetails.value = { note: details.note, exercises: details.exercises.map(item => ({ ...item })) }
    const result = await run(() => write<LessonResult>('/api/v1/coach/lessons/', {
      student_id: studentId.value, kind: kind.value, occurred_on: day.value, operation_key: operationKey, ...attemptedDetails.value,
    }))
    if (!result) return
    const changed = result.lesson.note !== details.note || result.lesson.exercises.length !== details.exercises.length ||
      result.lesson.exercises.some((item, index) => item.name !== details.exercises[index].name)
    receipt.value = { source: 'direct', id: result.lesson.id, pending: result.lesson.status !== 'voided' && changed, voided: result.lesson.status === 'voided',
      available: result.wallets.find(item => item.kind === kind.value)?.available }
    await saveDetails()
  }
  window.scrollTo(0, 0)
}
</script>

<template>
  <div class="desk-title"><h1>记一节课</h1><RouterLink to="/coach/lessons/batch/">批量记课 <Icon name="next" /></RouterLink></div>
  <section v-if="receipt" class="desk-section receipt" role="status">
    <Icon name="check" /><h2>{{ receipt.voided ? '原记课已作废' : '已记课，扣除 1 次' }}</h2>
    <p v-if="receipt.voided">请先查看记录，再决定是否重新记课。</p>
    <p>{{ student?.name }} · {{ date(day) }} · {{ kind && kinds[kind] }}</p>
    <p v-if="receipt.available != null">剩余可用 {{ receipt.available }} 次</p>
    <FormFeedback :error="error" />
    <template v-if="receipt.pending">
      <p>课时已扣，训练内容待保存。</p>
      <button type="button" class="button primary" :disabled="busy" @click="saveDetails">重试保存训练内容</button>
    </template>
    <RouterLink class="inline-action" :to="`/coach/${receipt.source === 'direct' ? 'lessons' : 'bookings'}/${receipt.id}/`">查看 / 补写记录 <Icon name="next" /></RouterLink>
    <button class="button primary full" :disabled="receipt.pending || busy" @click="next">再记一节</button>
  </section>
  <div v-else class="quick-record">
    <fieldset :disabled="busy">
      <QuickStudentPicker :recent="shortcuts.data.value?.recent ?? []" :selected="student" @select="studentId = $event.id" />
      <ResourceState :error="profile.error.value" :loading="profile.loading.value" @retry="profile.refresh" />
      <div class="day-field"><label for="lesson-day">上课日期</label><input id="lesson-day" v-model="day" type="date" :max="today()" required /></div>
      <template v-if="student">
        <div class="wallet-options">
          <button v-for="item in profile.data.value?.wallets" :key="item.kind" :aria-pressed="kind === item.kind" type="button" @click="kind = item.kind">
            <strong>{{ item.label }}</strong><span>可用 {{ item.available }} 次 · 已约 {{ item.reserved }} 次</span>
          </button>
        </div>
        <ResourceState :loading="bookings.loading.value" :error="bookings.error.value" @retry="bookings.refresh" />
        <RouterLink v-if="wallet && wallet.available < 1 && (!matching.length || separate)" class="inline-action" :to="`/coach/students/${student.id}/`">课时不足，查看学员课包 <Icon name="next" /></RouterLink>
      </template>
    </fieldset>
    <fieldset v-if="student" :disabled="busy">
      <div class="desk-head">
        <button class="exercise-toggle" type="button" :aria-expanded="choosing" @click="choosing = !choosing"><Icon :name="choosing ? 'close' : 'plus'" />{{ choosing ? '收起动作' : '添加动作' }}</button>
        <button v-if="last?.exercises.length" type="button" @click="reuse">沿用上次动作</button>
      </div>
      <ResourceState :error="shortcuts.error.value" @retry="shortcuts.refresh" />
      <div v-if="choosing && shortcuts.data.value" class="body-options">
        <button v-for="(label, key) in muscles" :key="key" type="button" :aria-pressed="bodyPart === key" @click="bodyPart = key">
          <MuscleIcon :group="key" />{{ label }}
        </button>
      </div>
      <div v-if="choosing" class="exercise-options">
        <button v-for="name in choices" :key="name" type="button" :aria-pressed="exercises.some(row => row.name === name)" @click="toggle(name)">{{ name }}</button>
      </div>
      <p v-if="!exercises.length" class="exercise-help">选填动作后，学员周报会显示对应的训练部位。</p>
      <div v-if="exercises.length" class="picked-exercises">
        <span>已选 {{ exercises.length }} 项</span>
        <button v-for="row in exercises" :key="row.name" type="button" :aria-label="`移除${row.name}`" @click="toggle(row.name)">{{ row.name }} <Icon name="close" /></button>
      </div>
      <label class="field"><span>训练备注（选填）</span><textarea v-model="note" rows="2" maxlength="4000" placeholder="记录动作表现和下次注意事项" /></label>
    </fieldset>
    <FormFeedback :error="error" />
    <p v-if="uncertain">请核对上课记录，或保持学员、日期和课包不变重试。</p>
    <div v-if="matching.length && !separate" class="desk-section booking-confirm">
      <h2>已有预约</h2>
      <div v-for="item in matching" :key="item.id" class="desk-row">
        <div class="grow"><strong>{{ item.session.title }}</strong><p>{{ time(item.session.start) }} · {{ item.session.location }}</p></div>
        <button type="button" class="button primary" :disabled="busy || !item.can_finish" @click="save(item)">{{ item.can_finish ? '确认完课 · 扣1次' : '尚未开课' }}</button>
      </div>
      <button type="button" class="inline-action" :disabled="busy" @click="separate = true">另记一节独立课程</button>
    </div>
    <template v-else>
      <button v-if="separate" type="button" class="inline-action" :disabled="busy" @click="separate = false">返回已有预约</button>
      <ResourceState :error="known.error.value" :loading="known.loading.value" @retry="known.refresh" />
      <section v-if="known.data.value?.pagination.total && !another && !attemptedDetails" class="desk-section booking-confirm">
        <h2>这一天已记过{{ known.data.value.pagination.total }}节课</h2>
        <p v-for="item in known.data.value.items" :key="`${item.source}:${item.id}`">{{ kinds[item.kind] }} · {{ item.source === 'direct' ? '直接记课' : '预约已完课' }} · {{ item.note || '未填文字' }}</p>
        <RouterLink class="inline-action" :to="{path:'/coach/lessons/',query:{student_id:studentId,day,kind}}">查看当天全部记录</RouterLink>
        <button type="button" class="inline-action" :disabled="busy" @click="another = true">确实是另一节课</button>
      </section>
      <VanButton type="primary" block :loading="busy" :disabled="!student || bookings.loading.value || !!bookings.error.value || !bookings.data.value || !wallet || wallet.available < 1 || !day || day > today() || (!attemptedDetails && (known.loading.value || !!known.error.value || !known.data.value || (!!known.data.value.pagination.total && !another)))" @click="save()">记一节课 · 扣1次</VanButton>
    </template>
    <RouterLink v-if="student" class="inline-action" :to="`/coach/students/${student.id}/`">查看学员历史与课包 <Icon name="next" /></RouterLink>
  </div>
</template>
