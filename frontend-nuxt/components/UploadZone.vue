<script setup lang="ts">
import { ref } from 'vue'

const emit = defineEmits<{
  (e: 'file-selected', file: File): void
}>()

const props = withDefaults(defineProps<{
  isProcessing?: boolean
  error?: string | null
}>(), {
  isProcessing: false,
  error: null,
})

const preview = ref<string | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const selectedFile = ref<File | null>(null)

function triggerSelect() {
  fileInput.value?.click()
}

function handleFiles(files: FileList | null) {
  if (!files?.length) return
  const file = files[0]
  
  // Проверка типа файла
  if (!file.type.startsWith('image/')) {
    emit('file-selected', file) // Пусть родитель обработает ошибку
    return
  }
  
  selectedFile.value = file
  
  // Создаём превью
  const reader = new FileReader()
  reader.onload = (e) => {
    preview.value = e.target?.result as string
  }
  reader.readAsDataURL(file)
}

function onDrop(event: DragEvent) {
  event.preventDefault()
  handleFiles(event.dataTransfer?.files ?? null)
}

function onFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  handleFiles(target.files)
}

function submit() {
  if (!selectedFile.value || props.isProcessing) return
  emit('file-selected', selectedFile.value)
}
</script>

<template>
  <div
    class="flex h-full flex-col justify-between rounded-2xl border border-dashed border-slate-300 bg-white p-6 shadow-sm transition hover:border-blue-400"
    @dragover.prevent
    @drop="onDrop"
  >
    <div>
      <h2 class="mb-2 text-xl font-semibold text-slate-900">Загрузка паспорта</h2>
      <p class="mb-6 text-sm text-slate-500">
        Поддерживаются форматы JPG, PNG, WEBP. Изображение обрабатывается на сервере,
        результат сохраняется с уникальным идентификатором.
      </p>

      <div
        class="flex min-h-[240px] flex-col items-center justify-center rounded-xl border border-slate-200 bg-slate-50 px-6 py-10 text-center cursor-pointer transition hover:bg-slate-100"
        @click="triggerSelect"
      >
        <input
          ref="fileInput"
          type="file"
          accept="image/*"
          class="hidden"
          :disabled="isProcessing"
          @change="onFileChange"
        />
        <div v-if="preview" class="mb-4 flex w-full justify-center">
          <img :src="preview" alt="Предпросмотр паспорта" class="max-h-40 rounded-lg shadow-md" />
        </div>
        <div v-else class="mb-4">
          <svg
            class="mx-auto h-12 w-12 text-slate-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              stroke-linecap="round"
              stroke-linejoin="round"
              stroke-width="2"
              d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
            />
          </svg>
        </div>
        <p class="text-lg font-medium text-slate-700">Выберите или перетащите изображение</p>
        <p class="mt-1 text-xs text-slate-500">Минимум 150 DPI, максимум 20 МБ</p>
      </div>
    </div>

    <button
      :disabled="!selectedFile || isProcessing"
      class="mt-6 inline-flex items-center justify-center rounded-xl bg-blue-600 px-6 py-3 text-base font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
      @click="submit"
    >
      <span v-if="isProcessing">Обработка...</span>
      <span v-else>Распознать документ</span>
    </button>

    <p v-if="error" class="mt-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
      {{ error }}
    </p>
  </div>
</template>

