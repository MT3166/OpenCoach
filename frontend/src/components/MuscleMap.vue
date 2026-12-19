<script setup lang="ts">
import type { MuscleGroup } from '../api/types'

defineProps<{ days: Record<MuscleGroup, number> }>()
const legend = ['无记录', '1 天', '2 天', '3 天及以上']
const figures: { label: string; regions: Partial<Record<MuscleGroup, string>> }[] = [
  {
    label: '正面',
    regions: {
      shoulders: 'M76 36Q95 34 93 55Q85 53 81 45Z',
      chest: 'M61 40Q68 36 76 38L83 49Q82 59 69 58L61 56Z',
      core: [
        'M61 59Q67 58 71 61L70 68L61 67Z M61 69L70 70L69 77L61 76Z',
        'M61 78L69 79L68 86L61 87Z M61 89L68 88L66 101L61 106Z',
        'M73 59L81 55L79 64L73 68Z M72 70L79 66L77 78L71 83Z',
        'M71 85L77 80L79 91L68 99Z',
      ].join(' '),
      arms: [
        'M85 52Q96 56 96 73L91 77Q84 69 85 52Z M83 53L84 67L90 78Q83 74 82 66Z',
        'M97 75Q105 78 106 92L111 106L107 107L96 87L93 79Z',
        'M91 80Q96 89 105 108L99 102Q89 91 91 80Z',
      ].join(' '),
      legs: [
        'M80 94Q91 113 82 148L79 136Q82 112 72 102Z',
        'M71 104Q83 113 77 141L73 149Q68 127 71 104Z',
        'M62 111L69 104L68 129Q63 122 62 111Z M69 131Q76 148 71 153Q65 150 69 131Z',
        'M81 140L81 154L76 151Z M80 163Q88 172 84 188L82 208L78 184Z',
        'M73 164L78 162L76 185L80 208Q70 184 73 164Z',
      ].join(' '),
    },
  },
  {
    label: '背面',
    regions: {
      shoulders: 'M77 37Q92 34 93 54Q82 49 77 37Z',
      back: [
        'M61 29L66 25Q68 33 77 36L71 41Q66 54 61 59Z',
        'M73 42L77 39L83 50Q80 57 69 56Z M62 61L68 57Q78 60 82 53L78 70L66 82Z',
        'M61 64L65 83L61 97Z M67 82L77 73L78 89L63 97Z',
      ].join(' '),
      arms: [
        'M84 51L92 55Q96 63 96 75L91 71Z M83 52L89 72L90 78Q81 70 83 52Z',
        'M96 76Q106 80 106 95L111 107L104 101Z M91 78L95 79L104 107Q91 92 91 78Z',
      ].join(' '),
      glutes: 'M62 100L78 91L83 103Q71 99 62 110Z M61 113Q72 98 83 105L85 117Q74 123 62 116Z',
      legs: [
        'M63 118L69 120L71 142Q65 133 63 118Z M71 121L80 120L76 144L73 151Z',
        'M82 119L85 118Q85 140 80 153L78 145Z',
        'M73 162Q81 165 77 188Q68 183 73 162Z M79 162Q87 167 84 186L79 190Z',
        'M74 188L80 193L81 209Z M81 191L85 188L83 207Z',
      ].join(' '),
    },
  },
]
</script>

<template>
  <figure class="muscle-map">
    <div class="muscle-figures" aria-hidden="true">
      <div v-for="figure in figures" :key="figure.label">
        <svg viewBox="0 0 120 232" focusable="false" stroke-linejoin="round">
          <path fill="var(--heat-neutral)" d="M60 3C47 3 49 13 50 19L54 26V30L44 35Q27 34 26 51L22 74Q15 80 14 94L8 108L4 112L2 119L6 116L5 126L10 124L14 115L15 109L25 95L31 81L37 70L39 61L42 77L40 91Q29 112 38 147L39 159Q31 174 36 193L37 210L29 222Q26 227 37 226L45 222L43 208L49 181L48 164L51 151L59 116H61L69 151L72 164L71 181L77 208L75 222L83 226Q94 227 91 222L83 210L84 193Q89 174 81 159L82 147Q91 112 80 91L78 77L81 61L83 70L89 81L95 95L105 109L106 115L110 124L115 126L114 116L118 119L116 112L112 108L106 94Q105 80 98 74L94 51Q93 34 76 35L66 30V26L70 19C71 13 73 3 60 3Z" />
          <g v-for="side in ['translate(0)', 'translate(120 0) scale(-1 1)']" :key="side" :transform="side">
            <path v-for="(shape, group) in figure.regions" :key="group" :d="shape" :data-group="group"
              :fill="'var(--heat-' + Math.min(3, days[group]) + ')'" stroke="var(--heat-paper)" stroke-width="1.3" />
          </g>
        </svg>
        <span>{{ figure.label }}</span>
      </div>
    </div>
    <figcaption class="muscle-legend">
      <span v-for="(label, index) in legend" :key="label">
        <i :style="{ background: 'var(--heat-' + index + ')' }" aria-hidden="true" />{{ label }}
      </span>
    </figcaption>
  </figure>
</template>

<style scoped>
.muscle-map { margin: 0; min-width: 0; }
.muscle-figures { display: flex; justify-content: center; gap: 14px; text-align: center; background: var(--heat-paper); border-radius: 14px; padding: 12px 8px 8px; }
.muscle-figures > div { min-width: 0; }
.muscle-figures svg { display: block; width: 112px; max-width: 100%; height: auto; margin: auto; }
.muscle-figures span { font-size: .75rem; color: var(--muted); }
.muscle-legend { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px 10px; margin-top: 8px; font-size: .75rem; }
.muscle-legend span { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; }
.muscle-legend i { width: 10px; height: 10px; border: 1px solid #56655e; border-radius: 3px; }
</style>
