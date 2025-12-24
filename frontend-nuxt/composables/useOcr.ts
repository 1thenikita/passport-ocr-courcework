import { useOcrStore, type OcrResult } from '~/stores/useOcrStore';

export const useOcr = () => {
  const config = useRuntimeConfig();
  const store = useOcrStore();
  const API_BASE_URL = config.public.apiUrl || 'http://localhost:8000';

  const uploadAndProcess = async (file: File): Promise<OcrResult> => {
    store.setProcessing(true);
    store.setError(null);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch(`${API_BASE_URL}/api/v1/ocr/process`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: 'Ошибка сервера' }));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }

      const data = await response.json();
      const result: OcrResult = {
        id: data.id,
        fullName: data.full_name,
        series: data.series,
        number: data.number,
        birthDate: data.birth_date,
        birthPlace: data.birth_place,
        gender: data.gender,
        divisionCode: data.division_code,
        issueDate: data.issue_date,
        issuedBy: data.issued_by,
        registrationAddress: data.registration_address,
        rawText: data.raw_text,
        confidence: data.confidence,
        model: data.model,
        processedAt: data.processed_at,
      };

      store.setResult(result);
      return result;
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Неизвестная ошибка';
      store.setError(errorMessage);
      throw err;
    } finally {
      store.setProcessing(false);
    }
  };

  const getResultById = async (id: string): Promise<OcrResult | null> => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/ocr/result/${id}`);

      if (!response.ok) {
        if (response.status === 404) {
          return null;
        }
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      const result: OcrResult = {
        id: data.id,
        fullName: data.full_name,
        series: data.series,
        number: data.number,
        birthDate: data.birth_date,
        birthPlace: data.birth_place,
        gender: data.gender,
        divisionCode: data.division_code,
        issueDate: data.issue_date,
        issuedBy: data.issued_by,
        registrationAddress: data.registration_address,
        rawText: data.raw_text,
        confidence: data.confidence,
        model: data.model,
        processedAt: data.processed_at,
      };

      return result;
    } catch (err) {
      console.error('Ошибка получения результата:', err);
      return null;
    }
  };

  return {
    uploadAndProcess,
    getResultById,
  };
};
