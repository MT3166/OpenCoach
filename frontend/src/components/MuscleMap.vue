<script setup lang="ts">
import type { MuscleGroup } from '../api/types'

defineProps<{ days: Record<MuscleGroup, number> }>()

const figures = [
  {
    label: '正面',
    outline: 'M56,24 51,33 51,39 62,40 71,45 69,37 63,35 58,31ZM29,45 30,37 36,35 44,24 49,34 49,39 38,40ZM42,3 40,12 42,20 50,25 58,19 59,10 57,2 50,0ZM34,140 36,151 35,157 30,157 27,153 27,147 30,144ZM66,140 72,148 72,152 70,157 65,157 63,151Z',
    regions: {
      chest: 'M52,42 51,55 58,58 68,56 71,47 62,42ZM30,47 31,56 41,58 48,55 48,42 38,42Z',
      core: 'M69,63 67,57 59,60 60,83 66,79 67,70ZM34,78 31,63 32,57 41,59 39,63 39,84ZM56,59 58,64 58,93 55,104 51,108 51,57ZM44,59 49,57 48,107 44,104 41,91 41,64Z',
      arms: 'M17,68 18,71 23,66 29,54 28,49 20,56ZM71,49 70,55 76,66 82,72 83,69 79,56ZM69,56 69,62 76,73 78,70 76,67ZM22,69 30,56 30,61 23,73ZM6,89 10,75 15,70 16,74 19,73 4,98 0,100ZM84,70 83,73 80,73 95,98 100,100 93,89 90,76ZM78,72 78,78 80,84 92,101 95,100ZM7,101 19,84 22,77 21,72 5,99Z',
      shoulders: 'M78,53 79,41 71,36 71,47ZM28,47 21,53 20,41 24,37 29,37 27,43Z',
      glutes: 'M53,110 54,125 65,94 60,93 57,104ZM48,111 45,125 35,94 40,92 44,105Z',
      legs: 'M35,99 37,108 37,128 34,137 31,133 28,111 29,101 32,95ZM63,106 67,95 70,101 71,112 68,133 65,138 62,129 62,111ZM39,129 38,112 44,129 40,146 36,147 36,140ZM60,146 56,129 61,114 61,130 64,140 63,147ZM33,138 27,146 27,114 29,133ZM72,113 74,124 73,146 67,138 70,133ZM71,160 73,153 80,168 78,188 80,196 75,196ZM25,195 28,160 26,154 21,168 22,188 21,196ZM73,195 70,159 65,158 64,165 66,177ZM36,158 35,177 27,195 30,159Z',
    },
  },
  {
    label: '背面',
    outline: 'M51,0 46,1 41,6 40,13 45,20 56,20 59,14 60,5 56,1ZM34,153 31,159 34,166 37,163ZM66,154 63,163 67,166 69,159Z',
    regions: {
      back: 'M45,22 48,22 48,65 38,53 35,41 31,37 39,33 44,27ZM52,22 56,22 57,27 61,33 69,37 65,40 62,53 52,65 53,38ZM31,39 28,49 29,55 34,75 47,71 47,66 37,54 34,41ZM69,39 72,49 71,56 66,75 53,71 53,66 63,54 66,42ZM48,73 34,77 35,83 49,102 47,83ZM52,73 66,77 65,83 51,102 53,84Z',
      shoulders: 'M29,37 23,39 17,44 18,54 27,46ZM71,37 78,40 83,45 82,54 72,45Z',
      arms: 'M27,50 18,56 14,72 17,82 22,64 27,56ZM74,50 82,56 86,73 83,82 78,63 73,56ZM27,58 27,69 23,75 19,77 23,66ZM73,58 77,65 80,77 77,75 73,69ZM86,76 91,83 93,94 100,106 96,104 84,84ZM14,76 0,106 4,104 16,83ZM81,80 77,78 79,85 93,109 94,105ZM19,80 22,78 21,84 7,109 5,105Z',
      glutes: 'M45,100 30,109 31,126 47,121 49,115ZM55,99 51,114 52,121 68,126 70,119 69,109ZM48,123 41,126 45,144 49,129ZM52,123 59,126 55,144 51,129Z',
      legs: 'M29,122 31,129 37,126 34,150 29,158 27,131ZM71,122 69,129 64,126 66,150 71,158 74,132ZM39,126 44,146 40,167 36,153 37,135ZM62,126 64,153 60,167 56,146ZM29,160 25,180 24,193 26,197 29,193 32,167ZM37,165 33,172 31,180 30,192 34,200 39,191 39,169ZM63,165 61,169 62,191 66,200 71,192 67,170ZM71,160 76,179 77,193 74,197 72,194 68,168ZM29,196 30,196 34,202 31,220 27,198ZM70,196 74,198 70,220 67,202Z',
    },
  },
] satisfies { label: string; outline: string; regions: Partial<Record<MuscleGroup, string>> }[]

const legend = ['无记录', '1 天', '2 天', '3 天及以上']
</script>

<template>
  <figure class="muscle-map">
    <div class="muscle-figures" aria-hidden="true">
      <div v-for="figure in figures" :key="figure.label">
        <svg viewBox="-3 -4 106 228" focusable="false">
          <path :d="figure.outline" fill="var(--heat-neutral)" />
          <path v-for="(points, group) in figure.regions" :key="group" :d="points"
            :fill="`var(--heat-${Math.min(3, days[group])})`" stroke="var(--heat-paper)" stroke-width=".9" stroke-linejoin="round" />
        </svg>
        <span>{{ figure.label }}</span>
      </div>
    </div>
    <figcaption class="muscle-legend">
      <span v-for="(label, index) in legend" :key="label">
        <i :style="{ background: `var(--heat-${index})` }" aria-hidden="true" />{{ label }}
      </span>
    </figcaption>
  </figure>
</template>

<style scoped>
.muscle-map { margin: 0; min-width: 0; }
.muscle-figures { display: flex; justify-content: center; gap: 18px; align-items: end; text-align: center; background: var(--heat-paper); border-radius: 10px; padding: 10px 8px 8px; }
.muscle-figures svg { display: block; width: 86px; max-width: 100%; height: 170px; }
.muscle-figures span { font-size: .75rem; color: var(--muted); }
.muscle-legend { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px 8px; margin-top: 8px; font-size: .75rem; }
.muscle-legend span { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; }
.muscle-legend i { width: 10px; height: 10px; border: 1px solid #56655e; border-radius: 2px; }
</style>
