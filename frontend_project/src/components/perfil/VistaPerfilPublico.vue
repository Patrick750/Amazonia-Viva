<script setup>
import { ref, computed, watch } from 'vue'
import tarjetaTour from '@/components/catalogo/tarjeta-tour.vue'
import tarjetaProducto from '@/components/catalogo/tarjeta-producto.vue'
import ControlesImagen from './ControlesImagen.vue'
import clienteAxios from '@/api/axios.js'

const props = defineProps({
  perfil: {
    type: Object,
    required: true
  },
  esPropietario: {
    type: Boolean,
    default: true
  },
  rolLabel: {
    type: String,
    default: 'Usuario'
  }
})

// Foto y portada se guardan al instante en el servidor; el componente que lo usa se entera por el evento.
const emit = defineEmits(['imagen-cambiada'])
const fotoUrl = ref(props.perfil.foto_url || null)
const portadaUrl = ref(props.perfil.foto_portada_url || null)
watch(() => props.perfil.foto_url, (url) => { fotoUrl.value = url || null })
watch(() => props.perfil.foto_portada_url, (url) => { portadaUrl.value = url || null })

const alCambiarImagen = (tipo, url) => {
  if (tipo === 'perfil') fotoUrl.value = url
  else portadaUrl.value = url
  emit('imagen-cambiada', { tipo, url })
}

const categorias = ref(['Todos'])
const categoriaActiva = ref('Todos')
const filtroBusqueda = ref('')
const mostrarFiltrosAvanzados = ref(false)
const ordenCatalogo = ref('')
const filtroTipoTour = ref('')
const modalContactoAbierto = ref(false)

const items = ref([])
const cargando = ref(true)
const catalogError = ref('')

const cargarCatalogoPublico = async () => {
  if (!props.perfil?.id) {
    items.value = []
    categorias.value = ['Todos']
    cargando.value = false
    catalogError.value = ''
    return
  }

  cargando.value = true
  catalogError.value = ''
  try {
    const rol = (props.rolLabel || '').toLowerCase()
    let dataFetch = []

    if (rol === 'agencia') {
      const res = await clienteAxios.get('api/catalogo/tours/', {
        params: { agencia_id: props.perfil.id, page: 1, page_size: 100 }
      })
      const firstList = Array.isArray(res.data?.results)
        ? res.data.results
        : (Array.isArray(res.data) ? res.data : [])
      const acumulados = [...firstList]
      const totalPages = Number(res.data?.total_pages || 1)
      if (totalPages > 1) {
        const maxPages = Math.min(totalPages, 10)
        for (let p = 2; p <= maxPages; p++) {
          const nextRes = await clienteAxios.get('api/catalogo/tours/', {
            params: { agencia_id: props.perfil.id, page: p, page_size: 100 }
          })
          const nextList = Array.isArray(nextRes.data?.results)
            ? nextRes.data.results
            : (Array.isArray(nextRes.data) ? nextRes.data : [])
          acumulados.push(...nextList)
        }
      }
      dataFetch = acumulados.map(p => ({
        ...p,
        tipo: 'tour',
        categoria_unificada: p.categoria_paquete_nombre || p.categoria_nombre || 'Tours Selváticos'
      }))
    } else if (rol === 'proveedor') {
      const res = await clienteAxios.get('api/catalogo/productos/', {
        params: { proveedor_id: props.perfil.id }
      })
      const prodList = Array.isArray(res.data?.results)
        ? res.data.results
        : (Array.isArray(res.data) ? res.data : [])
      dataFetch = prodList.map(p => ({
        ...p,
        tipo: 'producto',
        categoria_unificada: p.nombre_categoria || 'Equipamiento'
      }))
    }

    items.value = dataFetch

    const catSpecs = new Set(dataFetch.map(i => i.categoria_unificada))
    categorias.value = ['Todos', ...Array.from(catSpecs)]
    if (!categorias.value.includes(categoriaActiva.value)) {
      categoriaActiva.value = 'Todos'
    }
  } catch (err) {
    console.error('Error cargando catálogo público:', err)
    catalogError.value = 'No se pudo cargar el catálogo en este momento.'
    items.value = []
    categorias.value = ['Todos']
  } finally {
    cargando.value = false
  }
}

watch(
  () => [props.perfil?.id, props.rolLabel],
  () => { cargarCatalogoPublico() },
  { immediate: true }
)

const sanitizarUrlHttps = (raw) => {
  if (typeof raw !== 'string') return null
  const trimmed = raw.trim()
  if (!trimmed || trimmed.startsWith('//')) return null
  const candidato = /^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed) ? trimmed : `https://${trimmed}`
  try {
    const u = new URL(candidato)
    return u.protocol === 'https:' ? u.href : null
  } catch {
    return null
  }
}

const facebookUrl = computed(() => sanitizarUrlHttps(props.perfil?.informacion_contacto?.facebook))
const instagramUrl = computed(() => sanitizarUrlHttps(props.perfil?.informacion_contacto?.instagram))
const tiktokUrl = computed(() => sanitizarUrlHttps(props.perfil?.informacion_contacto?.tiktok))
const webUrl = computed(() => sanitizarUrlHttps(props.perfil?.informacion_contacto?.web))
const whatsappUrl = computed(() => {
  const raw = props.perfil?.informacion_contacto?.whatsapp
  if (raw === null || raw === undefined) return null
  const digits = String(raw).replace(/\D/g, '')
  if (digits.length < 7 || digits.length > 15) return null
  return `https://wa.me/${digits}`
})
const telefonoHref = computed(() => {
  const raw = props.perfil?.numero_telefonico
  if (!raw) return null
  const cleaned = String(raw).replace(/[^\d+]/g, '')
  return cleaned.length >= 7 ? `tel:${cleaned}` : null
})

const itemsFiltrados = computed(() => {
  let list = [...items.value]

  if (categoriaActiva.value !== 'Todos') {
    list = list.filter(item => item.categoria_unificada === categoriaActiva.value)
  }

  if (filtroTipoTour.value && (props.rolLabel || '').toLowerCase() === 'agencia') {
    list = list.filter(item => item.tipo_paquete === filtroTipoTour.value)
  }

  if (filtroBusqueda.value) {
    const term = filtroBusqueda.value.toLowerCase()
    list = list.filter(item => (item.nombre || item.titulo || '').toLowerCase().includes(term))
  }

  if (ordenCatalogo.value === 'precio_asc') {
    list.sort((a, b) => Number(a.precio || 0) - Number(b.precio || 0))
  } else if (ordenCatalogo.value === 'precio_desc') {
    list.sort((a, b) => Number(b.precio || 0) - Number(a.precio || 0))
  } else if (ordenCatalogo.value === 'rating_desc') {
    list.sort((a, b) => Number(b.rating || 0) - Number(a.rating || 0))
  }

  return list
})

const limpiarFiltrosCatalogo = () => {
  filtroBusqueda.value = ''
  categoriaActiva.value = 'Todos'
  ordenCatalogo.value = ''
  filtroTipoTour.value = ''
}

const getIniciales = computed(() => {
  const n = (props.perfil.first_name || props.perfil.nombreEmpresa || '').charAt(0)
  const a = (props.perfil.last_name || '').charAt(0)
  return (n + a).toUpperCase() || '?'
})

const nombreCompleto = computed(() => {
  return props.perfil.nombre_agencia ||
         props.perfil.nombre_empresa ||
         props.perfil.nombreEmpresa ||
         `${props.perfil.first_name || ''} ${props.perfil.last_name || ''}`.trim() ||
         'Usuario'
})

const tagUsuario = computed(() => {
  return `@${nombreCompleto.value.toLowerCase().replace(/\s+/g, '')}`
})
</script>

<template>
  <div class="bg-white min-h-screen pb-20 font-sans selection:bg-emerald-200">
    <!-- BLOQUE 1: Header de Identidad Estilo Facebook Reimagined -->
    <header class="relative bg-white border-b border-slate-100">
      <!-- Portada (16:9): al tocarla se ve en grande y, si es tuya, puedes agregarla, cambiarla o eliminarla -->
      <div class="relative w-full aspect-[21/9] md:h-64 bg-gradient-to-br from-emerald-800 to-slate-700 overflow-hidden">
        <img v-if="portadaUrl" :src="portadaUrl" alt="Portada" class="h-full w-full object-cover">
        <ControlesImagen tipo="portada" :url="portadaUrl" :editable="esPropietario" @cambio="alCambiarImagen('portada', $event)" />

        <div v-if="esPropietario" class="pointer-events-none absolute top-4 right-4 animate-pulse bg-black/60 backdrop-blur text-white text-[9px] uppercase font-bold tracking-widest px-3 py-1.5 rounded-full flex items-center gap-2 border border-white/10 shadow-lg">
          <svg class="w-3 h-3 text-emerald-400" fill="currentColor" viewBox="0 0 20 20"><path d="M10 12a2 2 0 100-4 2 2 0 000 4z"/><path fill-rule="evenodd" d="M.458 10C1.732 5.943 5.522 3 10 3s8.268 2.943 9.542 7c-1.274 4.057-5.064 7-9.542 7S1.732 14.057.458 10zM14 10a4 4 0 11-8 0 4 4 0 018 0z" clip-rule="evenodd"/></svg>
          Modo Previsualización
        </div>
      </div>

      <!-- Área de Identidad (No overlapping icons) -->
      <div class="max-w-4xl mx-auto px-4 sm:px-8 relative">
        <!-- Avatar floting partially over cover -->
        <div class="relative -mt-12 sm:-mt-16 mb-4 inline-block">
          <div class="w-24 h-24 sm:w-32 sm:h-32 rounded-3xl border-4 border-white shadow-2xl bg-white flex items-center justify-center overflow-hidden">
            <img v-if="fotoUrl" :src="fotoUrl" alt="Foto de perfil" class="w-full h-full object-cover">
            <span v-else class="text-3xl font-black text-slate-300">{{ getIniciales }}</span>
          </div>
          <ControlesImagen tipo="perfil" :url="fotoUrl" :editable="esPropietario" redondeo="rounded-3xl" posicion-boton="-bottom-1 -right-1" @cambio="alCambiarImagen('perfil', $event)" />
        </div>

        <!-- Info Grid -->
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
          <div>
            <h1 class="text-2xl sm:text-3xl font-black text-slate-800 tracking-tight flex items-center gap-2">
              {{ nombreCompleto }}
              <svg v-if="perfil.documentos_verificados_admin === true || perfil.proveedor_validado === true" class="w-6 h-6 text-emerald-600 fill-current" viewBox="0 0 24 24" title="Verificado por administración"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
            </h1>
            <p class="text-sm font-bold text-slate-400 mt-0.5">{{ tagUsuario }}</p>

            <!-- Redes Sociales (sanitizadas a https://) -->
            <div v-if="facebookUrl || instagramUrl || whatsappUrl || tiktokUrl || webUrl" class="flex gap-2.5 mt-3">
              <a v-if="facebookUrl"
                 :href="facebookUrl"
                 target="_blank"
                 rel="noopener noreferrer"
                 aria-label="Facebook"
                 class="w-7 h-7 bg-slate-50 hover:bg-blue-50 text-slate-400 hover:text-blue-600 rounded-lg flex items-center justify-center transition-all border border-slate-100"
                 title="Facebook">
                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>
              </a>
              <a v-if="instagramUrl"
                 :href="instagramUrl"
                 target="_blank"
                 rel="noopener noreferrer"
                 aria-label="Instagram"
                 class="w-7 h-7 bg-slate-50 hover:bg-pink-50 text-slate-400 hover:text-pink-600 rounded-lg flex items-center justify-center transition-all border border-slate-100"
                 title="Instagram">
                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"/></svg>
              </a>
              <a v-if="whatsappUrl"
                 :href="whatsappUrl"
                 target="_blank"
                 rel="noopener noreferrer"
                 aria-label="WhatsApp"
                 class="w-7 h-7 bg-slate-50 hover:bg-green-50 text-slate-400 hover:text-green-600 rounded-lg flex items-center justify-center transition-all border border-slate-100"
                 title="WhatsApp">
                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z"/></svg>
              </a>
              <a v-if="tiktokUrl"
                 :href="tiktokUrl"
                 target="_blank"
                 rel="noopener noreferrer"
                 aria-label="TikTok"
                 class="w-7 h-7 bg-slate-50 hover:bg-slate-100 text-slate-400 hover:text-slate-800 rounded-lg flex items-center justify-center transition-all border border-slate-100"
                 title="TikTok">
                <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M19.59 6.69a4.83 4.83 0 01-3.77-4.25V2h-3.45v13.67a2.89 2.89 0 01-2.88 2.5 2.89 2.89 0 01-2.89-2.89 2.89 2.89 0 012.89-2.89c.28 0 .54.04.79.1V9.01a6.33 6.33 0 00-.79-.05 6.34 6.34 0 00-6.34 6.34 6.34 6.34 0 006.34 6.34 6.34 6.34 0 006.33-6.34V8.69a8.18 8.18 0 004.78 1.52V6.76a4.85 4.85 0 01-1.01-.07z"/></svg>
              </a>
              <a v-if="webUrl"
                 :href="webUrl"
                 target="_blank"
                 rel="noopener noreferrer"
                 aria-label="Sitio web"
                 class="w-7 h-7 bg-slate-50 hover:bg-emerald-50 text-slate-400 hover:text-emerald-600 rounded-lg flex items-center justify-center transition-all border border-slate-100"
                 title="Sitio web">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9"/></svg>
              </a>
            </div>
          </div>

          <div class="flex items-center gap-2">
            <button
              v-if="!esPropietario && (rolLabel || '').toLowerCase() !== 'turista'"
              type="button"
              @click="modalContactoAbierto = true"
              class="flex-1 md:flex-none px-8 py-2.5 bg-slate-900 hover:bg-slate-800 text-white rounded-xl font-bold text-sm shadow-xl shadow-slate-900/20 active:scale-95 transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500"
            >
              Contactar
            </button>
          </div>
        </div>

        <p class="text-sm sm:text-base text-slate-600 leading-relaxed font-normal max-w-2xl mb-6">
          {{ perfil.descripcion || "Sin descripción disponible para este perfil comercial." }}
        </p>

        <!-- Metadata Bar Real -->
        <div class="flex flex-wrap items-center gap-x-6 gap-y-4 border-t border-slate-100 py-5">
          <div v-if="perfil.email" class="flex items-center gap-2.5 text-xs sm:text-sm text-slate-500 font-bold">
            <div class="w-8 h-8 rounded-full bg-slate-50 flex items-center justify-center text-slate-400">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/></svg>
            </div>
            {{ perfil.email }}
          </div>
          <div v-if="perfil.numero_telefonico" class="flex items-center gap-2.5 text-xs sm:text-sm text-slate-500 font-bold">
            <div class="w-8 h-8 rounded-full bg-slate-50 flex items-center justify-center text-slate-400">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"/></svg>
            </div>
            {{ perfil.numero_telefonico }}
          </div>
          <div v-if="perfil.horario_atencion" class="flex items-center gap-2.5 text-xs sm:text-sm text-slate-500 font-bold">
            <div class="w-8 h-8 rounded-full bg-slate-50 flex items-center justify-center text-slate-400">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
            </div>
            {{ perfil.horario_atencion }}
          </div>
          <div v-if="perfil.documentos_verificados_admin === true || perfil.proveedor_validado === true" class="flex items-center gap-2.5 text-xs sm:text-sm text-emerald-700 font-bold">
            <div class="w-8 h-8 rounded-full bg-emerald-50 flex items-center justify-center text-emerald-600">
              <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M6.267 3.455a3.066 3.066 0 001.745-.723 3.066 3.066 0 013.976 0 3.066 3.066 0 001.745.723 3.066 3.066 0 012.812 2.812c.051.643.304 1.254.723 1.745a3.066 3.066 0 010 3.976 3.066 3.066 0 00-.723 1.745 3.066 3.066 0 01-2.812 2.812 3.066 3.066 0 00-1.745.723 3.066 3.066 0 01-3.976 0 3.066 3.066 0 00-1.745-.723 3.066 3.066 0 01-2.812-2.812 3.066 3.066 0 00-.723-1.745 3.066 3.066 0 010-3.976 3.066 3.066 0 00.723-1.745 3.066 3.066 0 012.812-2.812zm7.44 5.252a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/></svg>
            </div>
            Verificado por administración
          </div>
          <div v-else-if="perfil.documentacion_registrada || (perfil.nit || '').trim() || (perfil.rut || '').trim() || (perfil.rnt || '').trim()" class="flex items-center gap-2.5 text-xs sm:text-sm text-amber-700 font-bold">
            <div class="w-8 h-8 rounded-full bg-amber-50 flex items-center justify-center text-amber-600">
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
            </div>
            Doc. registrada
          </div>
        </div>
      </div>
    </header>

    <!-- CONTENEDOR COMERCIAL: Solo se muestra para Agencias y Proveedores -->
    <div v-if="['agencia', 'proveedor'].includes((rolLabel || '').toLowerCase())">
      <!-- BLOQUE 2: Barra de Control y Búsqueda (Sticky) -->
      <div class="sticky top-0 z-30 bg-white/90 backdrop-blur-md border-b border-slate-100 pb-2 pt-2">
        <div class="px-4 flex items-center gap-3">
          <!-- Input Buscador Minimalista -->
          <div class="relative flex-1">
            <svg class="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/></svg>
            <input
              v-model="filtroBusqueda"
              type="text"
              placeholder="Buscar en la tienda..."
              aria-label="Buscar en el catálogo"
              class="w-full bg-slate-100/80 border-transparent rounded-full py-2.5 pl-10 pr-4 text-sm font-medium text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:bg-white transition-all shadow-inner"
            >
          </div>
          <!-- Botón Filtros Avanzados -->
          <button
            type="button"
            aria-label="Filtros avanzados"
            :aria-expanded="mostrarFiltrosAvanzados"
            @click="mostrarFiltrosAvanzados = !mostrarFiltrosAvanzados"
            :class="[
              'w-10 h-10 rounded-full flex items-center justify-center shrink-0 border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500',
              mostrarFiltrosAvanzados ? 'bg-slate-900 border-slate-900 text-white' : 'bg-slate-100 border-slate-200 text-slate-600 hover:bg-slate-200'
            ]"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4"/></svg>
          </button>
        </div>

        <!-- Panel colapsable de filtros avanzados -->
        <div v-if="mostrarFiltrosAvanzados" class="px-4 pt-3 pb-1 flex flex-wrap items-center gap-3 border-t border-slate-100 mt-2">
          <div class="flex items-center gap-2">
            <label for="orden-catalogo-publico" class="text-xs font-bold text-slate-500">Ordenar:</label>
            <select
              id="orden-catalogo-publico"
              v-model="ordenCatalogo"
              class="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
            >
              <option value="">Relevancia</option>
              <option value="precio_asc">Precio: menor a mayor</option>
              <option value="precio_desc">Precio: mayor a menor</option>
              <option value="rating_desc">Mejor calificados</option>
            </select>
          </div>

          <div v-if="(rolLabel || '').toLowerCase() === 'agencia'" class="flex items-center gap-2">
            <label for="tipo-tour-publico" class="text-xs font-bold text-slate-500">Modalidad:</label>
            <select
              id="tipo-tour-publico"
              v-model="filtroTipoTour"
              class="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 focus:outline-none focus:ring-2 focus:ring-emerald-500/20"
            >
              <option value="">Todos</option>
              <option value="fijo">Fijo</option>
              <option value="flexible">Flexible</option>
            </select>
          </div>

          <button
            type="button"
            @click="limpiarFiltrosCatalogo"
            class="ml-auto text-xs font-bold text-emerald-700 hover:text-emerald-900 px-3 py-1.5 rounded-lg hover:bg-emerald-50 transition-colors"
          >
            Limpiar
          </button>
        </div>

        <!-- Fila de Chips (Overflow horizontal) -->
        <div class="mt-3 px-4 flex gap-2 overflow-x-auto scrollbar-none pb-1" style="-ms-overflow-style:none; scrollbar-width:none;">
          <button
            v-for="cat in categorias" :key="cat"
            type="button"
            @click="categoriaActiva = cat"
            :class="[
              'px-4 py-1.5 rounded-full text-[11px] font-bold transition-all whitespace-nowrap border',
              categoriaActiva === cat
                ? 'bg-slate-900 border-slate-900 text-white shadow-md shadow-slate-900/10'
                : 'bg-white border-slate-200 text-slate-600 active:bg-slate-50'
            ]"
          >
            {{ cat }}
          </button>
        </div>
      </div>

      <!-- BLOQUE 3: Feed de Catálogo (Visual Grid) -->
      <main class="p-1 sm:p-4 max-w-7xl mx-auto">
        <div v-if="cargando" class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-6 py-6">
          <div v-for="n in 3" :key="n" class="rounded-3xl border border-slate-100 bg-slate-50 p-4 animate-pulse space-y-3">
            <div class="h-44 rounded-2xl bg-slate-200"></div>
            <div class="h-4 w-3/4 rounded bg-slate-200"></div>
            <div class="h-3 w-1/2 rounded bg-slate-200"></div>
          </div>
        </div>

        <div v-else-if="catalogError" role="alert" class="flex flex-col items-center justify-center py-20 text-center px-6">
          <p class="text-sm font-bold text-rose-600 mb-3">{{ catalogError }}</p>
          <button
            type="button"
            @click="cargarCatalogoPublico"
            class="px-5 py-2.5 rounded-xl bg-slate-900 text-white text-xs font-bold hover:bg-slate-800 transition-colors"
          >
            Reintentar
          </button>
        </div>

        <div v-else-if="itemsFiltrados.length === 0" class="flex flex-col items-center justify-center py-20 text-center px-6">
          <div class="w-20 h-20 bg-slate-50 rounded-full flex items-center justify-center mb-4">
            <svg class="w-8 h-8 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"/></svg>
          </div>
          <h3 class="text-sm font-bold text-slate-600">Catálogo vacío</h3>
          <p class="text-xs text-slate-400 mt-1 max-w-xs">No se encontraron productos o tours en este momento.</p>
        </div>

        <div v-else class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-6">
          <template v-for="item in itemsFiltrados" :key="`${item.tipo}-${item.id}`">
            <tarjeta-tour v-if="item.tipo === 'tour'" :tour="item" />
            <tarjeta-producto v-else-if="item.tipo === 'producto'" :producto="item" />
          </template>
        </div>
      </main>
    </div>

    <!-- Modal Contacto -->
    <Teleport to="body">
      <div
        v-if="modalContactoAbierto"
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-contacto-titulo"
        tabindex="-1"
        @click.self="modalContactoAbierto = false"
        @keydown.esc="modalContactoAbierto = false"
        class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4"
      >
        <div class="bg-white rounded-3xl shadow-2xl max-w-md w-full p-6 space-y-5">
          <div class="flex items-center justify-between border-b border-slate-100 pb-3">
            <h2 id="modal-contacto-titulo" class="text-lg font-black text-slate-900">Contactar a {{ nombreCompleto }}</h2>
            <button
              type="button"
              aria-label="Cerrar modal de contacto"
              @click="modalContactoAbierto = false"
              class="w-8 h-8 rounded-full bg-slate-100 hover:bg-slate-200 flex items-center justify-center text-slate-600 font-bold"
            >
              ×
            </button>
          </div>

          <div class="space-y-3 text-sm">
            <a
              v-if="whatsappUrl"
              :href="whatsappUrl"
              target="_blank"
              rel="noopener noreferrer"
              class="flex items-center justify-between px-4 py-3 rounded-xl bg-emerald-50 text-emerald-800 font-bold hover:bg-emerald-100 transition-colors"
            >
              <span>Escribir por WhatsApp</span>
              <span>Abrir ↗</span>
            </a>

            <a
              v-if="telefonoHref"
              :href="telefonoHref"
              class="flex items-center justify-between px-4 py-3 rounded-xl bg-slate-50 text-slate-800 font-bold hover:bg-slate-100 transition-colors"
            >
              <span>Teléfono: {{ perfil.numero_telefonico }}</span>
              <span>Llamar</span>
            </a>

            <a
              v-if="perfil.email"
              :href="`mailto:${perfil.email}`"
              class="flex items-center justify-between px-4 py-3 rounded-xl bg-slate-50 text-slate-800 font-bold hover:bg-slate-100 transition-colors"
            >
              <span class="truncate">{{ perfil.email }}</span>
              <span>Correo</span>
            </a>

            <p v-if="perfil.horario_atencion" class="text-xs text-slate-500 pt-1">
              <strong>Horario de atención:</strong> {{ perfil.horario_atencion }}
            </p>

            <p v-if="!whatsappUrl && !telefonoHref && !perfil.email" class="text-sm text-slate-500">
              Este comercio aún no ha publicado canales directos de contacto.
            </p>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
/* Eliminar barra de scroll sutilmente en webkit */
.scrollbar-none::-webkit-scrollbar {
  display: none;
}
</style>
