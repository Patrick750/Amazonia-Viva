<script setup>
import { ref, onMounted, computed } from 'vue';
import axios from '@/api/axios.js';
import { useNotificacion } from '@/composables/useNotificacion';

const { mostrarNotificacion } = useNotificacion();

const experiencias = ref([]);
const isLoading = ref(true);
const errorCarga = ref('');

// State for Rating Modal
const showRatingModal = ref(false);
const selectedExp = ref(null);
const rating = ref(0);
const comment         = ref('');
const isSubmitting    = ref(false);
const ratingError     = ref('');
const downloadingZip  = ref(null);
const searchQuery     = ref('');
const searchDate      = ref('');

const fetchData = async () => {
    isLoading.value = true;
    errorCarga.value = '';
    try {
        const { data } = await axios.get('api/turista/experiencias/');
        experiencias.value = Array.isArray(data) ? data : [];
    } catch (error) {
        console.error('Error fetching experiences:', error);
        errorCarga.value = error.response?.data?.error || error.response?.data?.detail || 'No se pudieron cargar tus experiencias. Intenta nuevamente.';
    } finally {
        isLoading.value = false;
    }
};

const openRating = (exp) => {
    selectedExp.value = exp;
    rating.value = exp.calificacion?.puntuacion || 0;
    comment.value = exp.calificacion?.comentario || '';
    ratingError.value = '';
    showRatingModal.value = true;
};

const submitRating = async () => {
    if (rating.value === 0) return;
    isSubmitting.value = true;
    ratingError.value = '';
    try {
        await axios.post(`api/experiencias/${selectedExp.value.id}/feedback/`, {
            puntuacion: rating.value,
            comentario: comment.value
        });
        await fetchData();
        showRatingModal.value = false;
        mostrarNotificacion('Calificación guardada correctamente.', 'exito');
    } catch (error) {
        console.error('Error submitting rating:', error);
        ratingError.value = error.response?.data?.error || error.response?.data?.detail || 'No se pudo guardar tu calificación. Inténtalo de nuevo.';
    } finally {
        isSubmitting.value = false;
    }
};

const downloadImage = (url, name) => {
    const link = document.createElement('a');
    link.href = url;
    link.download = name || 'evidencia.jpg';
    link.target = '_blank';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
};

const downloadPack = async (expId, tourName) => {
    downloadingZip.value = expId;
    try {
        const response = await axios.get(`api/experiencias/${expId}/zip/`, {
            responseType: 'blob'
        });

        // Crear un link temporal para la descarga
        const url = window.URL.createObjectURL(response.data);
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', `fotos-${tourName.replace(/\s+/g, '-')}.zip`);
        document.body.appendChild(link);
        link.click();

        // Limpiar
        document.body.removeChild(link);
        window.URL.revokeObjectURL(url);
    } catch (error) {
        console.error('Error downloading zip pack:', error);
        mostrarNotificacion('Hubo un error al generar el archivo ZIP. Inténtalo de nuevo.', 'error');
    } finally {
        downloadingZip.value = null;
    }
};

const filteredExperiencias = computed(() => {
    let list = experiencias.value;

    // 1. Filtro por texto (Nombre de tour o agencia)
    if (searchQuery.value.trim()) {
        const query = searchQuery.value.toLowerCase();
        list = list.filter(exp =>
            (exp.tour_nombre || '').toLowerCase().includes(query) ||
            (exp.agencia?.nombre || '').toLowerCase().includes(query)
        );
    }

    // 2. Filtro por fecha exacta (Usando fecha_raw para coincidencia ISO)
    if (searchDate.value) {
        list = list.filter(exp => exp.fecha_raw === searchDate.value);
    }

    return list;
});

const clearFilters = () => {
    searchQuery.value = '';
    searchDate.value = '';
};

onMounted(fetchData);
</script>

<template>
  <div class="min-h-screen bg-[#0a1410] text-white font-sans selection:bg-emerald-500/30">
    <div class="max-w-4xl mx-auto px-6 py-12">
      
      <!-- Volver -->
      <router-link to="/mi-perfil" class="inline-flex items-center gap-2 text-emerald-400 font-black uppercase text-[10px] tracking-widest mb-8 hover:text-white transition-colors group/back">
        <svg class="w-4 h-4 transition-transform group-hover/back:-translate-x-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M10 19l-7-7m0 0l7-7m-7 7h18"/></svg>
        Mi Perfil
      </router-link>

      <!-- Encabezado -->
      <header class="mb-12">
        <h1 class="text-5xl font-black tracking-tighter mb-2">Mis Experiencias</h1>
        <p class="text-gray-400 text-lg">Revive tus aventuras y comparte tus opiniones</p>
      </header>

      <!-- Skeleton Loading -->
      <div v-if="isLoading" class="space-y-6">
        <div v-for="i in 2" :key="i" class="bg-[#12221b] h-64 rounded-2xl animate-pulse border border-[#1e362a]"></div>
      </div>

      <div v-else-if="errorCarga" role="alert" class="py-16 px-6 text-center bg-[#12221b] rounded-3xl border border-rose-500/20 space-y-4">
        <p class="text-sm font-bold text-rose-300">{{ errorCarga }}</p>
        <button type="button" @click="fetchData" class="px-6 py-3 rounded-2xl bg-emerald-500 text-black text-xs font-black uppercase tracking-widest hover:bg-emerald-400 transition-colors">
          Reintentar
        </button>
      </div>

      <!-- Buscador y Filtros -->
      <div v-else class="space-y-6">
        
        <div v-if="experiencias.length > 0" class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <!-- Buscador por Nombre -->
          <div class="relative group">
            <div class="absolute -inset-0.5 bg-gradient-to-r from-emerald-500/20 to-teal-500/20 rounded-2xl blur opacity-30 group-focus-within:opacity-100 transition duration-500"></div>
            <div class="relative bg-[#0f2318] border border-white/10 rounded-2xl flex items-center px-5 py-3 transition-all focus-within:border-emerald-500/50 shadow-2xl">
              <svg class="w-5 h-5 text-emerald-500/50 group-focus-within:text-emerald-400 transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
              </svg>
              <input 
                v-model="searchQuery"
                type="text" 
                placeholder="Busca el nombre del tour..."
                class="w-full bg-transparent border-none focus:ring-0 text-white placeholder:text-white/20 text-sm ml-3 font-medium"
              />
            </div>
          </div>

          <!-- Buscador por Fecha -->
          <div class="relative group">
            <div class="absolute -inset-0.5 bg-gradient-to-r from-emerald-500/20 to-teal-500/20 rounded-2xl blur opacity-30 group-focus-within:opacity-100 transition duration-500"></div>
            <div class="relative bg-[#0f2318] border border-white/10 rounded-2xl flex items-center px-5 py-3 transition-all focus-within:border-emerald-500/50 shadow-2xl">
              <svg class="w-5 h-5 text-emerald-500/50 group-focus-within:text-emerald-400 transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/>
              </svg>
              <input 
                v-model="searchDate"
                type="date" 
                class="w-full bg-transparent border-none focus:ring-0 text-white [color-scheme:dark] text-sm ml-3 font-medium"
              />
              <button
                v-if="searchDate"
                type="button"
                aria-label="Limpiar filtro de fecha"
                @click="searchDate = ''"
                class="cursor-pointer text-white/40 hover:text-white transition-colors ml-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-400 rounded"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12"/></svg>
              </button>
            </div>
          </div>
        </div>

        <div v-if="searchQuery || searchDate" class="flex justify-start">
          <button type="button" @click="clearFilters" class="text-[10px] font-black uppercase tracking-widest text-emerald-500 hover:text-emerald-400 transition-colors px-1">
            Limpiar todos los filtros
          </button>
        </div>

        <div v-if="experiencias.length === 0" class="py-20 text-center bg-[#12221b] rounded-3xl border border-dashed border-[#1e362a]">
          <svg class="w-16 h-16 text-gray-700 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M11 15l-3-3m0 0l3-3m-3 3h8M3 12a9 9 0 1118 0 9 9 0 01-18 0z"/></svg>
          <p class="text-xl font-bold text-gray-500">Aún no tienes experiencias registradas</p>
          <router-link to="/catalogo/tours" class="mt-4 inline-block text-emerald-400 font-black uppercase text-xs tracking-widest hover:underline">¡Empieza tu aventura ahora!</router-link>
        </div>

        <!-- Estado Vacío por Búsqueda -->
        <div v-else-if="filteredExperiencias.length === 0" class="py-20 text-center">
          <div class="inline-flex items-center justify-center w-16 h-16 rounded-full bg-emerald-500/10 mb-4 border border-emerald-500/20">
            <svg class="w-8 h-8 text-emerald-500/50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
            </svg>
          </div>
          <p class="text-xl font-bold text-gray-500">No encontramos resultados para tu búsqueda</p>
          <button type="button" @click="clearFilters" class="mt-4 text-emerald-400 font-black uppercase text-xs tracking-widest hover:underline">Limpiar todos los filtros</button>
        </div>

        <div v-for="exp in filteredExperiencias" :key="exp.id" class="bg-[#12221b] border border-[#1e362a] rounded-3xl shadow-2xl overflow-hidden transition-all hover:border-emerald-500/30 group">
          
          <!-- SECCIÓN SUPERIOR: Información y Estado -->
          <div class="p-8 pb-6 flex flex-col md:flex-row justify-between items-start gap-6">
            <div class="space-y-3">
              <h2 class="text-3xl font-black text-white leading-tight">{{ exp.tour_nombre }}</h2>
              
              <div class="flex flex-wrap gap-x-6 gap-y-2">
                <div class="flex items-center gap-2 text-gray-400 text-sm font-medium">
                  <svg class="w-4 h-4 text-emerald-500/60" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m4 0h1m-5 10h1m4 0h1m-5-4h1m4 0h1"/></svg>
                  {{ exp.agencia.nombre }}
                </div>
                <div class="flex items-center gap-2 text-gray-400 text-sm font-medium">
                  <svg class="w-4 h-4 text-emerald-500/60" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>
                  {{ exp.fecha }}
                </div>
                <div class="flex items-center gap-2 text-gray-400 text-sm font-medium">
                  <svg class="w-4 h-4 text-emerald-500/60" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z"/></svg>
                  {{ exp.personas }} viajeros
                </div>
              </div>
            </div>

            <div class="shrink-0">
              <span class="px-5 py-2 bg-emerald-500/10 text-emerald-400 text-[10px] font-black uppercase tracking-widest rounded-full border border-emerald-500/20 shadow-[0_0_15px_rgba(16,185,129,0.1)]">
                {{ exp.estado }}
              </span>
            </div>
          </div>

          <!-- SECCIÓN MEDIA: Evidencias -->
          <div class="px-8 py-6 bg-black/10 border-y border-white/5">
            <h4 class="text-[10px] font-black uppercase tracking-widest text-gray-500 mb-4 flex items-center gap-2">
              <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>
              Evidencias Fotográficas
            </h4>
            
            <div v-if="exp.evidencias.length > 0" class="flex flex-nowrap gap-4 overflow-x-auto pb-4 scrollbar-hide">
              <div v-for="ev in exp.evidencias" :key="ev.id" class="shrink-0 w-32 h-32 rounded-2xl overflow-hidden border border-white/10 relative group/pic">
                <img :src="ev.url" class="w-full h-full object-cover transition-transform group-hover/pic:scale-110">
                <button type="button" aria-label="Descargar foto de evidencia" @click="downloadImage(ev.url, `foto-${exp.tour_nombre}-${ev.id}`)" class="absolute inset-0 bg-black/60 sm:opacity-0 sm:group-hover/pic:opacity-100 focus-visible:opacity-100 transition-opacity flex items-center justify-center">
                  <svg class="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/></svg>
                </button>
              </div>
            </div>
            <div v-else class="py-8 text-center bg-[#1a2e24] rounded-2xl border border-dashed border-white/5 mx-2">
              <p class="text-[10px] text-gray-500 font-bold uppercase tracking-widest italic">La agencia aún no ha subido fotos de esta experiencia</p>
            </div>
          </div>

          <!-- SECCIÓN INFERIOR: Acciones -->
          <div class="p-8 pt-6 flex flex-wrap gap-4">
            <button type="button" @click="openRating(exp)" class="flex items-center gap-2 px-6 py-3 bg-white/5 border border-white/10 hover:border-emerald-500/40 hover:bg-white/10 rounded-2xl text-[11px] font-black uppercase tracking-widest transition-all">
              <svg class="w-5 h-5" :class="exp.calificacion ? 'text-yellow-500 fill-current' : 'text-gray-400'" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.54 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.784.57-1.838-.196-1.539-1.117l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"/></svg>
              {{ exp.calificacion ? 'Editar Calificación' : 'Calificar Experiencia' }}
            </button>

            <button
              v-if="exp.evidencias.length > 0"
              type="button"
              @click="downloadPack(exp.id, exp.tour_nombre)"
              :disabled="downloadingZip === exp.id"
              class="flex items-center gap-2 px-6 py-3 bg-emerald-500/5 text-emerald-400 border border-emerald-500/20 hover:bg-emerald-500/10 rounded-2xl text-[11px] font-black uppercase tracking-widest transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <svg v-if="downloadingZip === exp.id" class="animate-spin h-5 w-5 text-emerald-400" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/></svg>
              {{ downloadingZip === exp.id ? 'Preparando ZIP...' : 'Descargar Pack Fotos' }}
            </button>
          </div>

        </div>
      </div>

    </div>

    <!-- MODAL DE CALIFICACIÓN -->
    <div
      v-if="showRatingModal"
      role="dialog"
      aria-modal="true"
      aria-labelledby="rating-modal-title"
      tabindex="-1"
      @keydown.esc="showRatingModal = false"
      class="fixed inset-0 z-[100] flex items-center justify-center p-4"
    >
      <div class="absolute inset-0 bg-[#0a1410]/95 backdrop-blur-sm" @click="showRatingModal = false"></div>
      
      <div class="relative bg-[#12221b] border border-white/10 rounded-3xl shadow-2xl w-full max-w-lg p-8 animate-fade-in-up">
        <h3 id="rating-modal-title" class="text-2xl font-black mb-1">¿Qué te pareció el tour?</h3>
        <p class="text-emerald-400 font-bold text-xs uppercase tracking-widest mb-8">{{ selectedExp?.tour_nombre }}</p>

        <div class="space-y-8">
          <!-- Estrellas -->
          <div class="flex justify-center gap-3">
            <button v-for="i in 5" :key="i" type="button" :aria-label="`Calificar con ${i} ${i === 1 ? 'estrella' : 'estrellas'}`" @click="rating = i" class="transition-transform hover:scale-125">
              <svg class="w-10 h-10" :class="i <= rating ? 'text-yellow-500 fill-current' : 'text-white/10'" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.54 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.784.57-1.838-.196-1.539-1.117l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"/></svg>
            </button>
          </div>

          <!-- Comentario -->
          <div class="space-y-2">
            <label class="text-[10px] font-black uppercase tracking-[0.2em] text-gray-500">Cuéntanos más (opcional)</label>
            <textarea 
              v-model="comment" 
              placeholder="Tu opinión nos ayuda a mejorar..."
              class="w-full bg-black/40 border border-white/10 rounded-2xl p-4 text-sm focus:outline-none focus:border-emerald-500/50 transition-all h-32 resize-none"
            ></textarea>
          </div>

          <p v-if="ratingError" role="alert" class="text-sm text-rose-400 bg-rose-500/10 border border-rose-500/20 rounded-xl px-4 py-3">
            {{ ratingError }}
          </p>

          <!-- Acciones -->
          <div class="flex flex-col gap-3">
            <button type="button" @click="submitRating" :disabled="isSubmitting || rating === 0" class="w-full bg-emerald-500 text-black py-4 rounded-2xl font-black uppercase text-xs tracking-widest hover:bg-emerald-400 transition-all shadow-[0_10px_20px_rgba(0,209,139,0.2)] disabled:opacity-50 disabled:cursor-not-allowed">
              {{ isSubmitting ? 'Guardando...' : 'Publicar Calificación' }}
            </button>
            <button type="button" @click="showRatingModal = false" class="w-full text-gray-500 font-bold uppercase text-[10px] tracking-widest hover:text-white transition-colors">
              Ahora no
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.scrollbar-hide::-webkit-scrollbar {
  display: none;
}
.scrollbar-hide {
  -ms-overflow-style: none;
  scrollbar-width: none;
}

@keyframes fade-in-up {
    from {
        opacity: 0;
        transform: translateY(20px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}
.animate-fade-in-up {
    animation: fade-in-up 0.4s ease-out forwards;
}
</style>
