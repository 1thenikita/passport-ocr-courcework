<template>
  <div class="bg-white rounded-lg shadow-lg p-6 border border-gray-200">
    <div class="flex items-center justify-between mb-4">
      <h3 class="text-xl font-semibold text-gray-800">Распознанные данные паспорта</h3>
      <span
        v-if="status"
        :class="[
          'px-3 py-1 rounded-full text-sm font-medium',
          status === 'success' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
        ]"
      >
        {{ status === 'success' ? 'Успешно' : 'Обработка...' }}
      </span>
    </div>

    <div v-if="data" class="space-y-4">
      <!-- ФИО -->
      <div class="border-b pb-3">
        <label class="text-sm font-medium text-gray-500">ФИО</label>
        <p class="text-lg font-semibold text-gray-900 mt-1">
          {{ data.fullName || 'Не распознано' }}
        </p>
      </div>

      <!-- Серия и номер -->
      <div class="grid grid-cols-2 gap-4 border-b pb-3">
        <div>
          <label class="text-sm font-medium text-gray-500">Серия</label>
          <p class="text-base text-gray-900 mt-1 font-mono">
            {{ data.series || '—' }}
          </p>
        </div>
        <div>
          <label class="text-sm font-medium text-gray-500">Номер</label>
          <p class="text-base text-gray-900 mt-1 font-mono">
            {{ data.number || '—' }}
          </p>
        </div>
      </div>

      <!-- Дата рождения -->
      <div class="border-b pb-3">
        <label class="text-sm font-medium text-gray-500">Дата рождения</label>
        <p class="text-base text-gray-900 mt-1">
          {{ data.birthDate || 'Не распознано' }}
        </p>
      </div>

      <!-- Место рождения -->
      <div class="border-b pb-3" v-if="data.birthPlace">
        <label class="text-sm font-medium text-gray-500">Место рождения</label>
        <p class="text-base text-gray-900 mt-1">
          {{ data.birthPlace }}
        </p>
      </div>

      <!-- Пол -->
      <div class="border-b pb-3" v-if="data.gender">
        <label class="text-sm font-medium text-gray-500">Пол</label>
        <p class="text-base text-gray-900 mt-1">
          {{ data.gender }}
        </p>
      </div>

      <!-- Код подразделения -->
      <div class="border-b pb-3">
        <label class="text-sm font-medium text-gray-500">Код подразделения</label>
        <p class="text-base text-gray-900 mt-1 font-mono">
          {{ data.divisionCode || 'Не распознано' }}
        </p>
      </div>

      <!-- Дата выдачи -->
      <div class="border-b pb-3">
        <label class="text-sm font-medium text-gray-500">Дата выдачи</label>
        <p class="text-base text-gray-900 mt-1">
          {{ data.issueDate || 'Не распознано' }}
        </p>
      </div>

      <!-- Кем выдан -->
      <div class="border-b pb-3">
        <label class="text-sm font-medium text-gray-500">Кем выдан</label>
        <p class="text-base text-gray-900 mt-1">
          {{ data.issuedBy || 'Не распознано' }}
        </p>
      </div>

      <!-- Адрес регистрации -->
      <div v-if="data.registrationAddress">
        <label class="text-sm font-medium text-gray-500">Адрес регистрации</label>
        <p class="text-base text-gray-900 mt-1">
          {{ data.registrationAddress }}
        </p>
      </div>
    </div>

    <div v-else class="text-center py-8 text-gray-500">
      Нет данных для отображения
    </div>
  </div>
</template>

<script setup lang="ts">
interface PassportData {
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
}

defineProps<{
  data?: PassportData | null;
  status?: 'success' | 'processing';
}>();
</script>
