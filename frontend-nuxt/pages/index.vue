<script setup lang="ts">
import UploadZone from '~/components/UploadZone.vue'
import PassportCard from '~/components/PassportCard.vue'
import { useOcrStore } from '~/stores/useOcrStore'
import { useOcr } from '~/composables/useOcr'

const store = useOcrStore()
const { uploadAndProcess } = useOcr()

const handleFileUpload = async (file: File) => {
  try {
    store.setProcessing(true)
    const result = await uploadAndProcess(file)
    await navigateTo(`/result/${result.id}`)
  } catch (error) {
    console.error('Ошибка загрузки:', error)
  } finally {
    store.setProcessing(false)
  }
}
</script>

<template>
  <div class="container mx-auto max-w-5xl px-4 py-10">
    <section class="mb-10 rounded-3xl bg-white p-8 shadow-lg ring-1 ring-slate-100">
      <div class="flex flex-col gap-6 md:flex-row md:items-center">
        <div class="flex-1 space-y-4">
          <p class="rounded-full bg-blue-100 px-3 py-1 text-xs font-semibold uppercase text-blue-800">
            Курсовая БГИТУ · 2025
          </p>
          <h1 class="text-3xl font-semibold text-slate-900 md:text-4xl">
            Паспортный OCR сервис
          </h1>
          <p class="text-base text-slate-600">
            Загрузите скан основного разворота паспорта РФ, и модель на базе EasyOCR /
            PaddleOCR и дообученного CRNN извлечёт ключевые поля с постобработкой.
          </p>
          <div class="flex gap-4 text-sm text-slate-500">
            <span>EasyOCR · PaddleOCR · CRNN</span>
            <span>FastAPI + Nuxt 4</span>
          </div>
        </div>
        <div class="flex w-full flex-col gap-2 rounded-2xl border border-slate-100 bg-slate-50 p-6 text-sm text-slate-600 md:w-72">
          <p class="font-semibold text-slate-900">Pipeline</p>
          <ul class="space-y-2">
            <li>1. Перспективное преобразование</li>
            <li>2. EasyOCR + PaddleOCR</li>
            <li>3. CRNN (дообучен)</li>
            <li>4. Постобработка regex + словарь</li>
          </ul>
        </div>
      </div>
    </section>

    <section class="grid gap-6 lg:grid-cols-2">
      <UploadZone 
        class="h-full" 
        :is-processing="store.isProcessing"
        :error="store.error"
        @file-selected="handleFileUpload"
      />

      <div class="space-y-6">
        <PassportCard 
          v-if="store.currentResult" 
          :data="store.currentResult"
          :status="store.isProcessing ? 'processing' : 'success'"
        />
        <div
          v-else-if="!store.isProcessing"
          class="rounded-2xl border border-dashed border-slate-200 bg-white/80 p-6 text-center text-slate-500"
        >
          Результаты появятся сразу после распознавания паспорта.
        </div>
      </div>
    </section>
  </div>
</template>

