<script setup lang="ts">
import type { MuscleGroup } from '../api/types'

defineProps<{ group: MuscleGroup }>()
</script>

<template>
  <svg class="muscle-icon" viewBox="0 0 40 40" aria-hidden="true" focusable="false"
    fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
    <g v-if="group === 'arms'">
      <path class="target" d="M13 24c2-7 10-10 15-5l4-2 4 10c-9 6-22 9-31 3l1-6 5-14 6-4 5 4-4 5-4-1-1 10Z" />
      <path d="M13 24q5 4 9 1m-12-7 4 2m13-1 2 3M14 9l4 1" />
    </g>
    <g v-else-if="group === 'legs'">
      <path d="M16 4q-7 8-4 17l-3 9-5 4q0 2 3 2h7l7-12q4-3 4-7l5-9" />
      <path class="target" d="M16 4q-7 8-4 17l6 2q8-2 8-10l4-5m-9 0-5 12" />
      <path d="M11 26q6 1 4 7m4-10 3 1" />
    </g>
    <g v-else-if="group === 'glutes'">
      <path d="M9 5q2 6-1 11t0 19m23-30q-2 6 1 11t0 19M20 25v10M10 10q10 4 20 0" />
      <path class="target" d="M20 18C14 8 4 16 7 25q6 5 13 0 7 5 13 0c3-9-7-17-13-7Z" />
      <path d="M20 18v7" />
    </g>
    <g v-else-if="group === 'core'">
      <path d="M7 6c0 8 5 15 3 27m23-27c0 8-5 15-3 27M8 10l8 3m16-3-8 3M10 26l7 7m13-7-7 7" />
      <path class="target" d="M13 10q7-6 14 0l-1 15-6 8-6-8Z" />
      <path d="M20 8v24m-6-16q6-3 12 0m-12 6q6-3 12 0" />
    </g>
    <g v-else>
      <path d="M15 4v4l-8 4Q4 14 4 22l-1 6m22-24v4l8 4q3 2 3 10l1 6M9 20q5 6 4 15m18-15q-5 6-4 15" />
      <path v-if="group === 'shoulders'" class="target" d="M13 10Q2 10 4 23l6-3 3-10Zm14 0q11 0 9 13l-6-3-3-10Z" />
      <g v-if="group === 'back'">
        <path class="target" d="M15 8 7 12l5 5-3 3 5 9 6 5 6-5 5-9-3-3 5-5-8-4-5 3Z" />
        <path d="M20 11v21m-8-15q6 1 8 8 2-7 8-8" />
      </g>
      <g v-else>
        <path :class="{ target: group === 'chest' }" d="M20 15q-9-5-11 4 2 10 11 4 9 6 11-4-2-9-11-4Z" />
        <path d="M20 15v8m-5-15 5 3 5-3" />
      </g>
    </g>
  </svg>
</template>

<style scoped>
.muscle-icon { display: block; flex: none; width: 30px; height: 30px; color: var(--forest); }
.target { fill: var(--muscle-accent, #a3dfb2); }
</style>
