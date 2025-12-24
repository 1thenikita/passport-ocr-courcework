<template>
  <div class="bg-white rounded-lg shadow-lg overflow-hidden border border-gray-200">
    <div class="px-6 py-4 bg-gray-50 border-b">
      <h3 class="text-lg font-semibold text-gray-800">Структурированные данные (JSON)</h3>
    </div>
    <div class="p-6">
      <div class="bg-gray-900 rounded-lg p-4 overflow-x-auto">
        <pre class="text-sm text-green-400 font-mono">{{ formattedJson }}</pre>
      </div>
      <div class="mt-4 flex gap-2">
        <button
          @click="copyToClipboard"
          class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors text-sm font-medium"
        >
          Копировать JSON
        </button>
        <button
          @click="downloadJson"
          class="px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 transition-colors text-sm font-medium"
        >
          Скачать JSON
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{
  data: Record<string, any> | null;
}>();

const formattedJson = computed(() => {
  if (!props.data) return '{}';
  return JSON.stringify(props.data, null, 2);
});

const copyToClipboard = async () => {
  try {
    await navigator.clipboard.writeText(formattedJson.value);
    alert('JSON скопирован в буфер обмена');
  } catch (err) {
    console.error('Ошибка копирования:', err);
  }
};

const downloadJson = () => {
  const blob = new Blob([formattedJson.value], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `passport-data-${Date.now()}.json`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
};
</script>
