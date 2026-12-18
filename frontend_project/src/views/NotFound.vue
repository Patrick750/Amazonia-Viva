<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

const volverAtras = () => {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push('/')
  }
}
</script>

<template>
  <section class="min-h-[calc(100vh-140px)] bg-[#0a1a0f] text-white flex items-center justify-center px-6 py-20">
    <div class="max-w-xl w-full text-center space-y-6 rounded-3xl border border-white/10 bg-white/[0.03] p-8 sm:p-12 shadow-2xl">
      <p class="inline-flex items-center px-4 py-1.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-black uppercase tracking-[0.25em]">
        Error 404
      </p>

      <h1 class="text-4xl sm:text-5xl font-black tracking-tight text-white">
        Página no encontrada
      </h1>

      <p class="text-slate-300 text-base leading-relaxed">
        El enlace que intentaste abrir no existe o fue movido. Puedes volver a la página anterior o seguir explorando Amazonia Viva.
      </p>

      <div class="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
        <button
          type="button"
          @click="volverAtras"
          class="w-full sm:w-auto min-h-11 px-6 py-3 rounded-xl border border-white/15 bg-white/5 hover:bg-white/10 text-white font-bold text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400"
        >
          Volver atrás
        </button>

        <router-link
          to="/"
          class="w-full sm:w-auto min-h-11 inline-flex items-center justify-center px-6 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400"
        >
          Volver al inicio
        </router-link>

        <router-link
          to="/catalogo/tours"
          class="w-full sm:w-auto min-h-11 inline-flex items-center justify-center px-6 py-3 rounded-xl border border-emerald-500/30 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 font-bold text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400"
        >
          Explorar tours
        </router-link>
      </div>
    </div>
  </section>
</template>
