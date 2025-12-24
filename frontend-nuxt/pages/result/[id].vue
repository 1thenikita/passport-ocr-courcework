<script setup lang="ts">
import PassportCard from '~/components/PassportCard.vue'
import { useOcr } from '~/composables/useOcr'
import { useOcrStore } from '~/stores/useOcrStore'

definePageMeta({
  name: 'result',
})

const route = useRoute()
const { getResultById } = useOcr()
const store = useOcrStore()

const resultId = computed(() => route.params.id as string)

const { data: result, pending, error } = await useAsyncData(
  `ocr-result-${resultId.value}`,
  async () => {
    const res = await getResultById(resultId.value)
    if (res) {
      store.setResult(res)
    }
    return res
  },
  { watch: [resultId] }
)
</script>

<template>
  <div class="container mx-auto max-w-5xl px-4 py-10">
    <NuxtLink
      to="/"
      class="mb-6 inline-flex items-center gap-2 text-sm text-blue-600 hover:text-blue-800"
    >
      <svg class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
      </svg>
      На главную
    </NuxtLink>

    <div v-if="pending" class="rounded-2xl bg-white p-8 text-center shadow-lg">
      <div class="inline-block h-8 w-8 animate-spin rounded-full border-4 border-solid border-blue-600 border-r-transparent"></div>
      <p class="mt-4 text-slate-600">Загрузка результата...</p>
    </div>

    <div v-else-if="error || !result" class="rounded-2xl bg-red-50 p-8 text-center shadow-lg">
      <p class="text-red-600">
        {{ error ? 'Ошибка загрузки результата' : 'Результат не найден' }}
      </p>
      <p class="mt-2 text-sm text-slate-600">ID: {{ resultId }}</p>
    </div>

    <div v-else class="space-y-6">
      <div class="rounded-2xl bg-white p-6 shadow-lg">
        <h1 class="text-2xl font-semibold text-slate-900 mb-2">
          Результат распознавания
        </h1>
        <p class="text-sm text-slate-600">
          ID: <span class="font-mono text-slate-800">{{ resultId }}</span>
        </p>
      </div>

      <PassportCard 
        :data="result"
        status="success"
      />
    </div>
  </div>
</template>

