<template>
  <div class="min-h-screen bg-slate-50 text-slate-900">
    <NuxtLoadingIndicator color="#8b5cf6" :throttle="200" />
    <header class="border-b bg-white/70 backdrop-blur">
      <div class="mx-auto flex max-w-5xl items-center justify-between px-4 py-4">
        <NuxtLink to="/" class="flex items-center gap-2">
          <span class="rounded bg-primary-600 px-2 py-1 text-sm font-semibold text-white">
            Passport OCR
          </span>
          <span class="text-sm text-slate-500">
            Курсовой проект БГИТУ, 2025
          </span>
        </NuxtLink>
      </div>
    </header>
    <main class="mx-auto max-w-5xl px-4 py-6">
      <NuxtPage />
    </main>
  </div>
</template>

<style scoped>
:global(body) {
  font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI',
    sans-serif;
  background-color: #f8fafc;
  margin: 0;
}
</style>

