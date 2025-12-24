// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  devtools: { enabled: true },
  typescript: {
    strict: true,
    typeCheck: false // Отключаем для ускорения сборки
  },
  css: ['~/assets/css/tailwind.css'],
  modules: [
    '@pinia/nuxt',
    '@nuxtjs/tailwindcss'
  ],
  runtimeConfig: {
    public: {
      apiUrl: process.env.NUXT_PUBLIC_API_URL || 'http://localhost:8000'
    }
  },
  nitro: {
    routeRules: {
      '/api/**': { 
        proxy: { 
          to: process.env.NUXT_PUBLIC_API_URL || 'http://localhost:8000/**' 
        } 
      }
    }
  },
  app: {
    head: {
      title: 'Passport OCR – Курсовой проект БГИТУ',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'description', content: 'Распознавание паспортных данных гражданина РФ' }
      ]
    }
  }
})

