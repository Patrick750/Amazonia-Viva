<template>
  <footer class="bg-gray-950 text-gray-300 pt-16 pb-8 px-6">
    <div class="max-w-7xl mx-auto">
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-12 mb-16">
        
        <!-- Columna 1: Amazonia Viva -->
        <div class="space-y-6">
          <div class="flex items-center gap-3">
            <img src="../assets/public/amazon_logo.png" class="w-10 opacity-90" alt="Logo">
            <span class="text-xl font-bold text-white tracking-tight">{{ configLegal.razon_social }}</span>
          </div>
          <p class="text-sm leading-relaxed text-gray-400">
            Conectamos viajeros con la esencia más pura de la selva. Experiencias auténticas, guías locales y un compromiso inquebrantable con la sostenibilidad.
          </p>
          <div v-if="socialLinks.length" class="flex gap-4">
            <a
              v-for="social in socialLinks"
              :key="social.nombre"
              :href="social.url"
              target="_blank"
              rel="noopener noreferrer"
              class="w-9 h-9 rounded-full bg-gray-900 flex items-center justify-center hover:bg-emerald-600 transition-colors"
            >
              <span class="sr-only">{{ social.nombre }}</span>
              <svg v-if="social.id === 'instagram'" class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.254-.191 6.696-2.613 6.98-6.98.058-1.28.072-1.689.072-4.948 0-3.259-.014-3.669-.072-4.948-.196-4.354-2.617-6.78-6.98-6.98-1.281-.059-1.69-.073-4.948-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"/></svg>
              <svg v-else-if="social.id === 'facebook'" class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M22.675 0h-21.35c-.732 0-1.325.593-1.325 1.325v21.351c0 .731.593 1.324 1.325 1.324h11.495v-8.783h-2.954v-3.429h2.954v-2.527c0-2.925 1.787-4.52 4.398-4.52 1.251 0 2.328.093 2.641.135v3.061h-1.812c-1.419 0-1.694.675-1.694 1.664v2.187h3.39l-.441 3.429h-2.949v8.783h6.13c.731 0 1.324-.593 1.324-1.325v-21.35c0-.732-.593-1.325-1.324-1.325z"/></svg>
              <svg v-else class="w-5 h-5" fill="currentColor" viewBox="0 0 24 24"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg>
            </a>
          </div>
        </div>

        <!-- Columna 2: Destinos Populares -->
        <div>
          <h4 class="text-white font-bold mb-6">Destinos Populares</h4>
          <ul class="space-y-4 text-sm">
            <li><router-link :to="{ path: '/catalogo/tours', query: { q: 'Amazonas' } }" class="hover:text-emerald-500 transition-colors">Amazonas</router-link></li>
            <li><router-link :to="{ path: '/catalogo/tours', query: { q: 'Putumayo' } }" class="hover:text-emerald-500 transition-colors">Putumayo</router-link></li>
            <li><router-link :to="{ path: '/catalogo/tours', query: { q: 'Caquetá' } }" class="hover:text-emerald-500 transition-colors">Caquetá</router-link></li>
            <li><router-link :to="{ path: '/catalogo/tours', query: { q: 'Guaviare' } }" class="hover:text-emerald-500 transition-colors">Guaviare</router-link></li>
          </ul>
        </div>

        <!-- Columna 3: Información -->
        <div>
          <h4 class="text-white font-bold mb-6">Información</h4>
          <ul class="space-y-4 text-sm">
            <li><router-link to="/catalogo/tours" class="hover:text-emerald-500 transition-colors">Catálogo de Tours</router-link></li>
            <li><router-link to="/catalogo/productos" class="hover:text-emerald-500 transition-colors">Productos Locales</router-link></li>
            <li><router-link to="/estandar-paquetes" class="hover:text-emerald-500 transition-colors">Estándar de Actividades</router-link></li>
            <li><router-link to="/auth/signup" class="hover:text-emerald-500 transition-colors">Trabaja con nosotros</router-link></li>
          </ul>
        </div>

        <!-- Columna 4: Soporte y Contacto -->
        <div>
          <h4 class="text-white font-bold mb-6">Soporte y Contacto</h4>
          <ul class="space-y-4 text-sm">
            <li v-if="configLegal.telefono_soporte" class="flex items-start gap-3">
              <svg class="w-5 h-5 text-emerald-500 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"/></svg>
              <span>{{ configLegal.telefono_soporte }}</span>
            </li>
            <li v-else class="flex items-start gap-3">
              <svg class="w-5 h-5 text-emerald-500 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M18.364 5.636l-3.536 3.536m0 5.656l3.536 3.536M9.172 9.172L5.636 5.636m3.536 9.192l-3.536 3.536M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
              <span>Atención en línea a viajeros y operadores</span>
            </li>
            <li v-if="configLegal.correo_soporte" class="flex items-start gap-3">
              <svg class="w-5 h-5 text-emerald-500 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/></svg>
              <a :href="`mailto:${configLegal.correo_soporte}`" class="hover:text-emerald-400 transition-colors break-all">
                {{ configLegal.correo_soporte }}
              </a>
            </li>
            <li class="flex items-start gap-3">
              <svg class="w-5 h-5 text-emerald-500 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"/><path d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"/></svg>
              <span>{{ configLegal.ciudad }}</span>
            </li>
          </ul>
        </div>
      </div>

      <!-- Fila Legal -->
      <div class="pt-8 border-t border-gray-900 flex flex-col md:flex-row justify-between items-center gap-4 text-xs tracking-wide">
        <div class="flex gap-6">
          <router-link to="/terminos" class="hover:text-white transition-colors">Términos y Condiciones</router-link>
          <router-link to="/privacidad" class="hover:text-white transition-colors">Política de Privacidad</router-link>
        </div>
        <div class="text-center md:text-right text-gray-500">
          <p>
            © {{ new Date().getFullYear() }} {{ configLegal.razon_social }}.
            <template v-if="configLegal.nit"> NIT {{ configLegal.nit }}.</template>
            <template v-if="configLegal.rnt"> RNT No. {{ configLegal.rnt }}.</template>
            <template v-else> Plataforma tecnológica de ecoturismo (RNT de cada operador verificable en su ficha).</template>
            Todos los derechos reservados.
          </p>
          <p class="mt-1">Apoyamos el turismo responsable y la protección de la infancia (Ley 679 de 2001 / Ley 1336 de 2009).</p>
        </div>
      </div>
    </div>
  </footer>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useConfigLegal } from '@/composables/useConfigLegal'

const { configLegal, cargarConfigLegal } = useConfigLegal()

onMounted(() => {
  cargarConfigLegal()
})

const socialLinks = computed(() => {
  const candidates = [
    { id: 'instagram', nombre: 'Instagram', url: (import.meta.env.VITE_SOCIAL_INSTAGRAM || '').trim() },
    { id: 'facebook', nombre: 'Facebook', url: (import.meta.env.VITE_SOCIAL_FACEBOOK || '').trim() },
    { id: 'youtube', nombre: 'YouTube', url: (import.meta.env.VITE_SOCIAL_YOUTUBE || '').trim() },
  ]
  return candidates.filter((item) => Boolean(item.url))
})
</script>
