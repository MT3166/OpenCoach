<script setup lang="ts">
import type { Exercise } from '../api/types'

defineProps<{ exercises: Exercise[] }>()
</script>

<template>
  <div v-if="exercises.length" class="exercise-summary">
    <span v-for="(exercise, index) in exercises" :key="index">
      {{ exercise.name }}<template v-if="exercise.sets"> · {{ exercise.sets }}组</template><template v-if="exercise.reps"> · {{ exercise.reps }}次</template><template v-if="exercise.weight != null"> · {{ exercise.weight }}kg</template><template v-if="exercise.duration"> · {{ exercise.duration }}秒</template>
    </span>
  </div>
</template>
