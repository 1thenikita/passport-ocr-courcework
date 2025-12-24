import { defineStore } from 'pinia';
import { ref, computed } from 'vue';

export interface OcrResult {
  id: string;
  fullName?: string;
  series?: string;
  number?: string;
  birthDate?: string;
  birthPlace?: string;
  gender?: string;
  divisionCode?: string;
  issueDate?: string;
  issuedBy?: string;
  registrationAddress?: string;
  rawText?: string;
  confidence?: number;
  model?: string;
  processedAt?: string;
}

export const useOcrStore = defineStore('ocr', () => {
  const currentResult = ref<OcrResult | null>(null);
  const isProcessing = ref(false);
  const error = ref<string | null>(null);
  const history = ref<OcrResult[]>([]);

  const hasResult = computed(() => currentResult.value !== null);

  const setResult = (result: OcrResult) => {
    currentResult.value = result;
    history.value.unshift(result);
    // Храним последние 10 результатов
    if (history.value.length > 10) {
      history.value = history.value.slice(0, 10);
    }
    error.value = null;
  };

  const setProcessing = (processing: boolean) => {
    isProcessing.value = processing;
    if (processing) {
      error.value = null;
    }
  };

  const setError = (err: string) => {
    error.value = err;
    isProcessing.value = false;
  };

  const clearResult = () => {
    currentResult.value = null;
    error.value = null;
  };

  const getResultById = (id: string): OcrResult | undefined => {
    return history.value.find((r) => r.id === id);
  };

  return {
    currentResult,
    isProcessing,
    error,
    history,
    hasResult,
    setResult,
    setProcessing,
    setError,
    clearResult,
    getResultById,
  };
});
