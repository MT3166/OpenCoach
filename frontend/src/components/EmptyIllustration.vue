<script setup lang="ts">
defineProps<{ scene: 'schedule' | 'booking' | 'training' }>()
</script>

<template>
  <svg class="empty-art" :data-scene="scene" viewBox="0 0 180 128" aria-hidden="true" focusable="false"
    fill="none" stroke="#153f36" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round">
    <path fill="#e1f3df" stroke="none" d="M19 77C12 51 47 41 60 26 84-1 129 5 143 31c9 16 25 26 19 51-8 35-130 48-143-5Z" />
    <ellipse cx="91" cy="108" rx="67" ry="7" fill="#79b797" stroke="none" />
    <g v-if="scene === 'schedule'">
      <path fill="#409576" d="M58 32h70l21 70H38Z" />
      <g transform="translate(51 26) skewX(-11)">
        <rect width="88" height="76" rx="7" fill="#fffef7" />
        <path fill="#a6de7c" d="M0 21V7Q0 0 7 0h74q7 0 7 7v14Z" />
        <path stroke-width="5" d="M17-6V7M44-6V7M71-6V7" />
        <path stroke="#89bfa7" stroke-width="7" stroke-dasharray="2 15" d="M15 35h64M15 49h44M15 63h25" />
        <path d="m54 49 5 5 11-13" stroke="#168263" stroke-width="4" />
      </g>
      <circle cx="127" cy="88" r="23" fill="#f6bc6b" />
      <circle cx="127" cy="88" r="17" fill="#fffdf3" stroke-width="1.6" />
      <path d="M127 77v12l8 4" stroke-width="3" />
    </g>
    <g v-else-if="scene === 'booking'">
      <path d="M66 57C63 13 107 12 109 54M77 54c-1-24 22-27 22 0" stroke-width="5" />
      <path fill="#5bad8b" d="M33 99q-4-3-2-13l6-22q4-13 18-13h71q17 1 21 15l5 21q3 17-14 18H45Z" />
      <path fill="#a3e49c" d="M38 63q4-12 16-12h67q-12 3-14 18l-2 29q0 7 10 7H45q-16 0-14-14Z" />
      <path d="M40 67h57m18 5h31M55 51l-4 53m38-53-4 53" stroke-width="4" />
      <path d="M60 58C59 15 101 11 99 58" stroke="#154f3a" stroke-width="6" />
      <g transform="rotate(-13 126 63)">
        <path fill="#fffef8" d="M113 31h25v13l5 7v38q0 6-6 6h-22q-6 0-6-6V51l5-7Z" />
        <rect x="113" y="24" width="25" height="12" rx="3" fill="#f6bc6b" />
        <path fill="#c7ef99" d="M109 57h34v24h-34Z" />
        <path d="M126 63v12m-6-6h12" />
      </g>
      <path fill="#fffefa" d="M64 73h15l-1 12H63Z" />
    </g>
    <g v-else>
      <g transform="rotate(-9 86 60)">
        <rect x="54" y="20" width="74" height="84" rx="7" fill="#58a485" />
        <rect x="60" y="26" width="62" height="71" rx="3" fill="#fffef8" />
        <path fill="#a6de7c" d="M74 32V19h9a8 8 0 0 1 16 0h9v13Z" />
        <path d="m70 49 4 4 8-10m-12 21 4 4 8-10" stroke="#188461" stroke-width="3" />
        <path d="M90 49h19M90 64h13" stroke="#74ac97" stroke-width="4" />
      </g>
      <g transform="rotate(12 103 90)">
        <rect x="62" y="85" width="87" height="10" rx="4" fill="#fffdf2" />
        <g v-for="offset in [68,126]" :key="offset" :transform="'translate(' + offset + ' 0)'">
          <rect y="74" width="14" height="32" rx="4" fill="#f6bc6b" />
          <rect x="6" y="70" width="12" height="40" rx="4" fill="#ffda8d" />
        </g>
      </g>
    </g>
    <path d="M27 27v14m-7-7h14m118-22v10m-5-5h10" stroke="#78ca90" stroke-width="3.5" />
    <circle cx="41" cy="18" r="3.5" fill="#f6bc6b" stroke="none" />
  </svg>
</template>

<style scoped>
.empty-art { display: block; width: 146px; max-width: 100%; height: auto; margin: 0 auto 12px; }
</style>
