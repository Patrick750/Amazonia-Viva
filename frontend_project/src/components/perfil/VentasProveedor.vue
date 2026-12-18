<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import axios from '@/api/axios'
import { useNotificacion } from '@/composables/useNotificacion'

const props = defineProps({
  perfil: { type: Object, default: () => ({}) }
})

const route = useRoute()
const { mostrarNotificacion } = useNotificacion()

// ── STATE ─────────────────────────────────────────────────────────────────
const rawData      = ref({ reservasAgrupadas: [], rechazadosAgrupados: [], cancelaciones: [] })
const loading      = ref(true)
const errorMsg     = ref('')
const globalSearch = ref('')
const searchQuery  = ref('')
const exporting = ref(false)
const exportingGlobal = ref(false)
const exportFormat = ref('XLS')
const currentTab   = ref('pendientes')
const currentPage  = ref(1)
const perPage      = ref(10)
const sortKey      = ref('fecha_pedido')
const sortAsc      = ref(false)
const activeMenu   = ref(null)
const dropdownPos  = ref({ top: 0, right: 0 })
const isSidebarOpen = ref(false)

// Paginación por Mes
const selectedMonth = ref('') // Formato: 'YYYY-MM'

// Filtros Avanzados
const showFilters  = ref(false)
const fDateFrom    = ref('')
const fDateTo      = ref('')
const fMinVal      = ref(null)
const fMaxVal      = ref(null)
const fMinQty      = ref(null)
const fMaxQty      = ref(null)

// ── CONSTANTS ─────────────────────────────────────────────────────────────
const TAB_STATE_MAP = {
  pendientes: ['Pendiente de Empaque'],
  encamino:   ['Enviado', 'En Tránsito', 'Llegó'],
  entregados: ['Entregado'],
  anulados:   ['Cancelado', 'Rechazado', 'Devuelto', 'Reembolsado']
}

const TABS = [
  { id: 'pendientes', label: 'Pedidos Activos' },
  { id: 'encamino',   label: 'En Camino / Llegó' },
  { id: 'entregados', label: 'Entregados' },
  { id: 'anulados',   label: 'Anulados' }
]

const BADGE_MAP = {
  'Pendiente de Empaque': { text: 'Pendiente',   cls: 'badge-warn',    dot: '#fbbf24' },
  'Confirmado':           { text: 'Confirmado',  cls: 'badge-warn',    dot: '#fbbf24' },
  'Enviado':              { text: 'Enviado',     cls: 'badge-info',    dot: '#60a5fa' },
  'En Tránsito':          { text: 'En Tránsito', cls: 'badge-info',    dot: '#60a5fa' },
  'Llegó':                { text: 'Llegó',       cls: 'badge-llegó',   dot: '#2dd4bf' },
  'Entregado':            { text: 'Entregado',   cls: 'badge-success', dot: '#4ade80' },
  'Devuelto':             { text: 'Devuelto',    cls: 'badge-error',   dot: '#f87171' },
  'Rechazado':            { text: 'Rechazado',   cls: 'badge-error',   dot: '#f87171' },
  'Cancelado':            { text: 'Cancelado',   cls: 'badge-error',   dot: '#f87171' },
  'Reembolsado':          { text: 'Reembolsado', cls: 'badge-neutral', dot: '#9ba8a0' }
}

const NEXT_STATE_MAP = {
  'Pendiente de Empaque': 'Enviado',
  'Enviado':              'En Tránsito',
  'En Tránsito':          'Llegó',
  'Llegó':                'Entregado'
}

const NAV_ITEMS = [
  { label: 'Dashboard',     to: '/panel/dashboard',        icon: 'grid'  },
  { label: 'Ver Ventas',    to: '/panel/gestion-reservas', icon: 'chart' },
  { label: 'Mis Productos', to: '/panel/productos',        icon: 'box'   },
  { label: 'Mi Perfil',     to: '/perfil',                 icon: 'user'  }
]

const ICONS = {
  grid:  `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>`,
  chart: `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>`,
  box:   `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>`,
  user:  `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>`
}

// ── FETCH ──────────────────────────────────────────────────────────────────
const fetchData = async () => {
  loading.value = true
  errorMsg.value = ''
  try {
    const { data } = await axios.get('/api/proveedor/gestion-logistica/')
    rawData.value = data
  } catch (e) {
    console.error('VentasProveedor fetch error:', e)
    errorMsg.value = e.response?.data?.error || e.response?.data?.detail || 'No pudimos cargar tus ventas. Intenta nuevamente.'
  } finally {
    loading.value = false
  }
}

onMounted(fetchData)

// ── COMPUTED ───────────────────────────────────────────────────────────────
const allOrders = computed(() => {
  const src = [
    ...(rawData.value?.reservasAgrupadas   || []),
    ...(rawData.value?.rechazadosAgrupados || [])
  ]
  const out = []
  for (const g of src) {
    for (const dg of g.reservasPorFecha || []) {
      for (const t of dg.turistas || []) {
        out.push({ ...t, paquete: g.paquete, fecha_pedido: dg.fecha })
      }
    }
  }
  return out
})

const availableMonths = computed(() => {
  const months = new Set()
  allOrders.value.forEach(o => {
    if (o.fecha_pedido) {
      const key = o.fecha_pedido.substring(0, 7) // 'YYYY-MM'
      months.add(key)
    }
  })

  return Array.from(months)
    .sort((a,b) => b.localeCompare(a))
    .map(m => {
      const [y, mm] = m.split('-')
      const date = new Date(parseInt(y), parseInt(mm) - 1, 1)
      const label = date.toLocaleDateString('es-CO', { month: 'long', year: 'numeric' })
      return { value: m, label: label.charAt(0).toUpperCase() + label.slice(1) }
    })
})

const tabCounts = computed(() => {
  const c = {}
  for (const tab of TABS) {
    c[tab.id] = allOrders.value.filter(o =>
      (TAB_STATE_MAP[tab.id] || []).includes(o.estado)
    ).length
  }
  return c
})

const filtered = computed(() => {
  const states = TAB_STATE_MAP[currentTab.value] || []
  let rows = allOrders.value.filter(o => states.includes(o.estado))
  const q = (searchQuery.value || globalSearch.value).toLowerCase().trim()
  if (q) {
    rows = rows.filter(o =>
      (o.nombre || '').toLowerCase().includes(q) ||
      (o.producto_nombre || '').toLowerCase().includes(q) ||
      String(o.id_transaccion || '').includes(q)
    )
  }

  // 3. Filtros Avanzados
  if (fDateFrom.value) {
    const from = new Date(fDateFrom.value).getTime()
    rows = rows.filter(o => o.fecha_pedido && new Date(o.fecha_pedido).getTime() >= from)
  }
  if (fDateTo.value) {
    const to = new Date(fDateTo.value).getTime()
    rows = rows.filter(o => o.fecha_pedido && new Date(o.fecha_pedido).getTime() <= to)
  }
  if (fMinVal.value != null) {
    rows = rows.filter(o => Number(o.monto_total || 0) >= fMinVal.value)
  }
  if (fMaxVal.value != null) {
    rows = rows.filter(o => Number(o.monto_total || 0) <= fMaxVal.value)
  }
  if (fMinQty.value != null) {
    rows = rows.filter(o => (o.cupos || 0) >= fMinQty.value)
  }
  if (fMaxQty.value != null) {
    rows = rows.filter(o => (o.cupos || 0) <= fMaxQty.value)
  }

  // 4. Paginación por Mes
  if (selectedMonth.value) {
    rows = rows.filter(o => o.fecha_pedido && o.fecha_pedido.startsWith(selectedMonth.value))
  }

  return [...rows].sort((a, b) => {
    const vA = a[sortKey.value]
    const vB = b[sortKey.value]
    if (vA == null) return 1
    if (vB == null) return -1
    const cmp = String(vA).localeCompare(String(vB), 'es', { numeric: true })
    return sortAsc.value ? cmp : -cmp
  })
})

const totalRows  = computed(() => filtered.value.length)
const totalPages = computed(() => Math.max(1, Math.ceil(totalRows.value / perPage.value)))
const startRow   = computed(() => totalRows.value === 0 ? 0 : (currentPage.value - 1) * perPage.value + 1)
const endRow     = computed(() => Math.min(currentPage.value * perPage.value, totalRows.value))
const pageRows   = computed(() => {
  const s = (currentPage.value - 1) * perPage.value
  return filtered.value.slice(s, s + perPage.value)
})

// ── USER INFO ─────────────────────────────────────────────────────────────
const userName    = computed(() => props.perfil?.nombre || props.perfil?.nombre_empresa || localStorage.getItem('usuario') || 'Proveedor')
const userInitial = computed(() => userName.value.charAt(0).toUpperCase())
const isNavActive = (to) => route.path.startsWith(to)
const navIcon     = (name) => ICONS[name] || ICONS.grid

// ── ACTIONS ───────────────────────────────────────────────────────────────
const setTab = (id) => {
  currentTab.value  = id
  currentPage.value = 1
  searchQuery.value = ''
  activeMenu.value  = null
}

const resetFilters = () => {
  fDateFrom.value = ''
  fDateTo.value   = ''
  fMinVal.value   = null
  fMaxVal.value   = null
  fMinQty.value   = null
  fMaxQty.value   = null
  searchQuery.value = ''
  selectedMonth.value = ''
}

const hasActiveFilters = computed(() => {
  return fDateFrom.value || fDateTo.value || fMinVal.value != null || fMaxVal.value != null || fMinQty.value != null || fMaxQty.value != null
})

const toggleSort = (key) => {
  if (sortKey.value === key) sortAsc.value = !sortAsc.value
  else { sortKey.value = key; sortAsc.value = true }
}

const toggleMenu = (id, event) => {
  if (activeMenu.value === id) { activeMenu.value = null; return }
  const btn  = event.currentTarget
  const rect = btn.getBoundingClientRect()
  dropdownPos.value = {
    top:   rect.bottom + 6,
    right: window.innerWidth - rect.right
  }
  activeMenu.value = id
}
const closeMenu = () => { activeMenu.value = null }

const toggleSidebar = () => {
  isSidebarOpen.value = !isSidebarOpen.value
}

const leerErrorBlob = async (err, fallback) => {
  const raw = err?.response?.data
  if (raw instanceof Blob) {
    try {
      const text = await raw.text()
      const parsed = JSON.parse(text)
      return parsed?.error || parsed?.detail || fallback
    } catch {
      return fallback
    }
  }
  return raw?.error || raw?.detail || fallback
}

const actualizarEstado = async (order, nuevoEstado) => {
  closeMenu()
  if (nuevoEstado === 'Devuelto') {
    const confirmado = window.confirm('¿Confirmas registrar la devolución de este pedido entregado?')
    if (!confirmado) return
  }
  try {
    await axios.post('/api/proveedor/gestion-logistica/actualizar-estado/', {
      id_detalle: order.id_detalle,
      estado: nuevoEstado
    })
    mostrarNotificacion(`Estado actualizado a "${nuevoEstado}".`, 'exito')
    await fetchData()
  } catch (e) {
    console.error(e)
    mostrarNotificacion(e.response?.data?.error || e.response?.data?.detail || 'Error al actualizar el estado del pedido.', 'error')
  }
}

const anularPedido = async (order) => {
  closeMenu()
  if (!window.confirm('¿Estás seguro de que deseas anular este pedido? El stock será devuelto automáticamente.')) return
  try {
    await axios.post('/api/proveedor/gestion-logistica/anular/', { id_detalle: order.id_detalle })
    mostrarNotificacion('Pedido rechazado y stock restaurado.', 'exito')
    await fetchData()
  } catch (e) {
    console.error(e)
    mostrarNotificacion(e.response?.data?.error || e.response?.data?.detail || 'Error al anular el pedido.', 'error')
  }
}

async function ejecutarDescarga() {
  if (exporting.value) return

  if (filtered.value.length === 0) {
    mostrarNotificacion('No hay datos para exportar con los filtros actuales.', 'warning')
    return
  }

  exporting.value = true
  try {
    const payload = {
      detalles_ids: filtered.value.map(o => o.id_detalle),
      formato: exportFormat.value
    }

    const response = await axios.post('/api/proveedor/gestion-logistica/exportar/', payload, { responseType: 'blob' })
    descargarArchivo(response.data, `Reporte_Despacho_Personalizado`)
  } catch (err) {
    console.error(err)
    const msg = await leerErrorBlob(err, 'Error al exportar el reporte.')
    mostrarNotificacion(msg, 'error')
  } finally {
    exporting.value = false
  }
}

async function ejecutarDescargaGlobal() {
  if (exportingGlobal.value) return
  if (!selectedMonth.value) {
    mostrarNotificacion('Por favor selecciona un mes del selector para generar el reporte consolidado.', 'warning')
    return
  }
  exportingGlobal.value = true
  try {
    const response = await axios.post('/api/proveedor/gestion-logistica/exportar-global/', {
      mes: selectedMonth.value,
      formato: exportFormat.value
    }, { responseType: 'blob' })

    if (response.status === 200) {
      descargarArchivo(response.data, `Reporte_Consolidado_Mensual_${selectedMonth.value}`)
    } else {
      mostrarNotificacion('El servidor respondió con un error al generar el reporte.', 'error')
    }
  } catch (err) {
    console.error('Error en descarga global:', err)
    const msg = await leerErrorBlob(err, 'Error al conectar con el servidor para exportar el reporte consolidado.')
    mostrarNotificacion(msg, 'error')
  } finally {
    exportingGlobal.value = false
  }
}

function descargarArchivo(blob, filenamePrefix) {
  const url = window.URL.createObjectURL(new Blob([blob]))
  const link = document.createElement('a')
  link.href = url

  const ext = exportFormat.value.toLowerCase() === 'xls' ? 'xlsx' : exportFormat.value.toLowerCase()
  link.setAttribute('download', `${filenamePrefix}_${new Date().toISOString().slice(0,10)}.${ext}`)

  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}

// ── HELPERS ───────────────────────────────────────────────────────────────
const getBadge = (estado) => BADGE_MAP[estado] || { text: estado, cls: 'badge-neutral', dot: '#9ba8a0' }
const getNext  = (estado) => NEXT_STATE_MAP[estado] || null
const fDate    = (s) => s ? new Date(s).toLocaleDateString('es-CO', { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' }) : '—'

// Click outside to close menu — también cierra al hacer scroll
const handleOutsideClick = (e) => {
  if (!e.target.closest('.row-menu-wrapper') && !e.target.closest('.vp-dropdown-fixed')) closeMenu()
}
const handleScroll = () => closeMenu()
onMounted(() => {
  document.addEventListener('click', handleOutsideClick)
  window.addEventListener('scroll', handleScroll, true)
})
onBeforeUnmount(() => {
  document.removeEventListener('click', handleOutsideClick)
  window.removeEventListener('scroll', handleScroll, true)
})
</script>

<template>
  <div class="vp-shell">

    <!-- MOBILE SIDEBAR OVERLAY -->
    <div 
      v-if="isSidebarOpen" 
      class="vp-sidebar-overlay" 
      @click="isSidebarOpen = false"
    ></div>

    <!-- ═══════════════════════════════════════════════════════
         SIDEBAR
    ════════════════════════════════════════════════════════ -->
    <aside class="vp-sidebar" :class="{ 'is-mobile-open': isSidebarOpen }">

      <!-- Logo -->
      <div class="vp-logo">
        <div class="vp-logo-icon">
          <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
          </svg>
        </div>
        <div>
          <p class="vp-logo-brand">Amazonia Viva</p>
          <p class="vp-logo-role">Panel Proveedor</p>
        </div>
      </div>

      <!-- Nav -->
      <nav class="vp-nav" aria-label="Navegación principal">
        <p class="vp-nav-heading">Menú Principal</p>
        <router-link
          v-for="item in NAV_ITEMS"
          :key="item.to"
          :to="item.to"
          class="vp-nav-item"
          :class="{ 'is-active': isNavActive(item.to) }"
        >
          <span class="vp-nav-icon" v-html="navIcon(item.icon)"></span>
          <span class="vp-nav-label">{{ item.label }}</span>
          <span v-if="item.to === '/panel/gestion-reservas' && tabCounts.pendientes > 0" class="vp-nav-badge">{{ tabCounts.pendientes }}</span>
        </router-link>
      </nav>

      <!-- Footer -->
      <div class="vp-sidebar-footer">
        <div class="vp-user-card">
          <div class="vp-user-avatar">{{ userInitial }}</div>
          <div class="vp-user-meta">
            <p class="vp-user-name">{{ userName }}</p>
            <p class="vp-user-role">Proveedor Activo</p>
          </div>
        </div>
      </div>
    </aside>

    <!-- ═══════════════════════════════════════════════════════
         RIGHT PANEL
    ════════════════════════════════════════════════════════ -->
    <div class="vp-right">

      <!-- TOP BAR -->
      <header class="vp-topbar">
        <button class="vp-mobile-menu-btn" @click="toggleSidebar" aria-label="Abrir menú">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
            <line x1="3" y1="12" x2="21" y2="12"></line>
            <line x1="3" y1="6" x2="21" y2="6"></line>
            <line x1="3" y1="18" x2="21" y2="18"></line>
          </svg>
        </button>

        <nav class="vp-breadcrumbs" aria-label="Ubicación">

          <router-link to="/panel/dashboard" class="vp-bc-link">Panel</router-link>
          <span class="vp-bc-sep">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 18l6-6-6-6"/></svg>
          </span>
          <span class="vp-bc-current">Ver Ventas</span>
        </nav>

        <div class="vp-topbar-search">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
          </svg>
          <input
            v-model="globalSearch"
            type="text"
            placeholder="Búsqueda global..."
            class="vp-topbar-input"
            id="global-search-input"
          />
        </div>

        <div class="vp-topbar-actions">
          <button class="vp-icon-btn" @click="fetchData" title="Actualizar datos">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
              <path d="M1 4v6h6M23 20v-6h-6"/>
              <path d="M20.49 9A9 9 0 005.64 5.64L1 10m22 4-4.64 4.36A9 9 0 013.51 15"/>
            </svg>
          </button>
          <div class="vp-avatar-btn" :title="userName">{{ userInitial }}</div>
        </div>
      </header>

      <!-- MAIN CANVAS -->
      <main class="vp-canvas">

        <!-- Loading State -->
        <div v-if="loading" class="vp-loading-state">
          <div class="vp-spinner"></div>
          <p>Sincronizando registros de ventas...</p>
        </div>

        <div v-else-if="errorMsg" role="alert" class="vp-loading-state">
          <p style="color:#f87171; font-weight:700;">{{ errorMsg }}</p>
          <button type="button" class="vp-btn-primary" @click="fetchData">Reintentar</button>
        </div>

        <template v-else>
          <!-- SURFACE CARD -->
          <div class="vp-surface">

            <!-- ── VIEW HEADER ──────────────────────────────────────────── -->
            <div class="vp-view-header">
              <div class="vp-view-header-left">
                <h2 class="vp-view-title" id="ventas-title">Gestión de Ventas</h2>
                <p class="vp-view-subtitle">Monitorea y gestiona el ciclo completo de tus pedidos</p>
              </div>
              <div class="vp-view-header-right flex items-center gap-3">
                <div class="vp-export-selector flex items-center gap-2 bg-zinc-900/50 border border-border px-3 py-1.5 rounded-xl">
                  <span class="text-[10px] font-black text-text-2 uppercase tracking-widest">FORMATO:</span>
                  <select v-model="exportFormat" class="bg-transparent text-text-1 text-[10px] font-bold outline-none cursor-pointer">
                    <option value="CSV">CSV</option>
                    <option value="XLS">EXCEL</option>
                    <option value="PDF">PDF</option>
                  </select>
                </div>
                <button
                  type="button"
                  class="vp-btn-secondary" 
                  id="export-global-btn" 
                  @click="ejecutarDescargaGlobal"
                  :disabled="!selectedMonth || exportingGlobal"
                  title="Exportar todas las ventas del mes seleccionado"
                >
                  <svg v-if="exportingGlobal" class="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path></svg>
                  <svg v-else width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
                    <path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242M12 12v9m-4-4l4 4 4-4"/>
                  </svg>
                  Consolidado Mensual
                </button>
                <button
                  type="button"
                  class="vp-btn-primary" 
                  id="export-btn" 
                  @click="ejecutarDescarga"
                  :disabled="exporting"
                >
                  <svg v-if="exporting" class="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path></svg>
                  <svg v-else width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
                    <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/>
                    <polyline points="7 10 12 15 17 10"/>
                    <line x1="12" y1="15" x2="12" y2="3"/>
                  </svg>
                  Exportar Reporte
                </button>

              </div>
            </div>

            <!-- ── FILTER BAR ────────────────────────────────────────────── -->
            <div class="vp-filter-bar">
              <!-- Tabs -->
              <div class="vp-tabs-container">
                <div class="vp-tabs" role="tablist" aria-label="Estados de pedido">
                <button
                  v-for="tab in TABS"
                  :key="tab.id"
                  :id="`tab-${tab.id}`"
                  type="button"
                  role="tab"
                  :aria-selected="currentTab === tab.id"
                  class="vp-tab"
                  :class="{ 'is-active': currentTab === tab.id }"
                  @click="setTab(tab.id)"
                >
                  {{ tab.label }}
                  <span class="vp-tab-count">{{ tabCounts[tab.id] }}</span>
                </button>
              </div>
            </div>

              <!-- Paginación por Mes -->
              <div class="vp-month-selector">
                <select v-model="selectedMonth" class="vp-month-select" @change="currentPage = 1">
                  <option value="">Todos los meses</option>
                  <option v-for="m in availableMonths" :key="m.value" :value="m.value">
                    {{ m.label }}
                  </option>
                </select>
              </div>

              <!-- Local search -->
              <div class="vp-search-box">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
                </svg>
                <input
                  v-model="searchQuery"
                  type="text"
                  placeholder="Buscar pedido, cliente, producto..."
                  class="vp-search-input"
                  id="table-search-input"
                />
                <button v-if="searchQuery" type="button" class="vp-clear-search" @click="searchQuery = ''" title="Limpiar" aria-label="Limpiar búsqueda">
                  <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M18 6L6 18M6 6l12 12"/></svg>
                </button>
              </div>

              <!-- Advanced Filters Toggle -->
              <button
                type="button"
                class="vp-filters-toggle" 
                :class="{ 'is-active': showFilters || hasActiveFilters }"
                @click="showFilters = !showFilters"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
                  <path d="M22 3H2l8 9.46V19l4 2v-8.54L22 3z"/>
                </svg>
                <span>Filtros</span>
                <div v-if="hasActiveFilters" class="vp-filters-dot"></div>
              </button>
            </div>

            <!-- ── ADVANCED FILTERS PANEL ────────────────────────────────── -->
            <transition name="filter-slide">
              <div v-if="showFilters" class="vp-advanced-filters">
                <div class="vp-af-grid">
                  <!-- Col: Fecha -->
                  <div class="vp-af-col">
                    <label class="vp-af-label">Rango de Fecha</label>
                    <div class="vp-af-row">
                      <input type="date" v-model="fDateFrom" class="vp-af-input" placeholder="Desde" />
                      <span class="vp-af-sep">al</span>
                      <input type="date" v-model="fDateTo" class="vp-af-input" placeholder="Hasta" />
                    </div>
                  </div>
                  <!-- Col: Valor -->
                  <div class="vp-af-col">
                    <label class="vp-af-label">Valor del Pedido</label>
                    <div class="vp-af-row">
                      <input type="number" v-model.number="fMinVal" class="vp-af-input" placeholder="Min $" />
                      <span class="vp-af-sep">-</span>
                      <input type="number" v-model.number="fMaxVal" class="vp-af-input" placeholder="Max $" />
                    </div>
                  </div>
                  <!-- Col: Cantidad -->
                  <div class="vp-af-col">
                    <label class="vp-af-label">Cantidad (Unidades)</label>
                    <div class="vp-af-row">
                      <input type="number" v-model.number="fMinQty" class="vp-af-input" placeholder="Min" />
                      <span class="vp-af-sep">-</span>
                      <input type="number" v-model.number="fMaxQty" class="vp-af-input" placeholder="Max" />
                    </div>
                  </div>
                  <!-- Col: Acciones -->
                  <div class="vp-af-actions">
                    <button type="button" class="vp-af-clear" @click="resetFilters">Limpiar Todos</button>
                    <button type="button" class="vp-af-close" @click="showFilters = false">Cerrar</button>
                  </div>
                </div>
              </div>
            </transition>

            <!-- ── DATA DISPLAY (Table or Cards) ────────────────────────── -->
            <div class="vp-table-wrap" role="region" aria-labelledby="ventas-title">
              <!-- DESKTOP TABLE -->
              <table class="vp-table">
                <thead>
                  <tr>
                    <th class="vp-th" style="width:260px;">Producto</th>
                    <th class="vp-th vp-th--sort" @click="toggleSort('nombre')">
                      <span>Cliente</span>
                      <span class="vp-sort-icon" :class="{ '--active': sortKey === 'nombre', '--asc': sortAsc && sortKey === 'nombre' }">
                        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M7 15l5 5 5-5M7 9l5-5 5 5"/></svg>
                      </span>
                    </th>
                    <th class="vp-th">Referencia</th>
                    <th class="vp-th vp-th--sort" @click="toggleSort('fecha_pedido')">
                      <span>Fecha</span>
                      <span class="vp-sort-icon" :class="{ '--active': sortKey === 'fecha_pedido', '--asc': sortAsc && sortKey === 'fecha_pedido' }">
                        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M7 15l5 5 5-5M7 9l5-5 5 5"/></svg>
                      </span>
                    </th>
                     <th class="vp-th vp-th--sort" @click="toggleSort('cupos')">
                      <span>Cant.</span>
                      <span class="vp-sort-icon" :class="{ '--active': sortKey === 'cupos', '--asc': sortAsc && sortKey === 'cupos' }">
                        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M7 15l5 5 5-5M7 9l5-5 5 5"/></svg>
                      </span>
                    </th>
                    <th class="vp-th vp-th--sort" @click="toggleSort('monto_total')">
                      <span>Monto</span>
                      <span class="vp-sort-icon" :class="{ '--active': sortKey === 'monto_total', '--asc': sortAsc && sortKey === 'monto_total' }">
                        <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3"><path d="M7 15l5 5 5-5M7 9l5-5 5 5"/></svg>
                      </span>
                    </th>
                    <th class="vp-th">Tipo</th>
                    <th class="vp-th">Estado</th>
                    <th class="vp-th" style="text-align:center; width:72px;">Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  <!-- Empty State -->
                  <tr v-if="pageRows.length === 0" class="vp-empty-row">
                    <td colspan="9">
                      <div class="vp-empty-state">
                        <div class="vp-empty-icon-wrap">
                          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
                            <rect x="2" y="4" width="20" height="16" rx="2"/>
                            <path d="M8 2v4M16 2v4M2 10h20M9 16l2 2 4-4"/>
                          </svg>
                        </div>
                        <p class="vp-empty-title">Sin registros</p>
                        <p class="vp-empty-text">No hay pedidos registrados.</p>
                      </div>
                    </td>
                  </tr>
                  <tr v-for="order in pageRows" :key="order.id_detalle" class="vp-row">
                    <td class="vp-td">
                      <div class="vp-cell-product">
                        <div class="vp-thumb">
                          <img v-if="order.paquete?.portada" :src="order.paquete.portada" :alt="order.producto_nombre" />
                          <span v-else class="vp-thumb-fallback">{{ (order.producto_nombre || 'P').charAt(0) }}</span>
                        </div>
                        <div class="vp-product-text">
                          <span class="vp-product-name">{{ order.producto_nombre || 'Sin nombre' }}</span>
                          <span class="vp-product-pkg">{{ order.paquete?.nombre || '—' }}</span>
                        </div>
                      </div>
                    </td>
                    <td class="vp-td">
                      <span class="vp-cell-primary">{{ order.nombre || '—' }}</span>
                      <span class="vp-cell-secondary">{{ order.identificacion || '—' }}</span>
                      <span v-if="order.envio?.ciudad || order.envio?.direccion" class="vp-cell-secondary text-[10px]">
                        {{ [order.envio?.ciudad, order.envio?.direccion, order.envio?.apto].filter(Boolean).join(' · ') }}
                        <template v-if="order.envio?.telefono"> ({{ order.envio.telefono }})</template>
                      </span>
                    </td>
                    <td class="vp-td"><span class="vp-cell-mono text-[11px] font-bold">TRX-{{ order.id_transaccion }}</span></td>
                    <td class="vp-td">
                      <span class="vp-cell-primary text-[12px]">{{ fDate(order.fecha_pedido) }}</span>
                      <span class="vp-cell-secondary text-[10px]">REF: #{{ order.id_detalle }}</span>
                    </td>
                    <td class="vp-td">
                      <div class="flex flex-col">
                        <span class="vp-cell-qty font-black text-accent-depth text-[13px]">×{{ order.cupos ?? 1 }}</span>
                        <span class="text-[10px] text-text-3 font-bold">UNIDADES</span>
                      </div>
                    </td>
                    <td class="vp-td">
                      <div class="flex flex-col">
                        <span class="vp-cell-price font-black text-text-1 text-[13px]">${{ (order.monto_total || 0).toLocaleString() }}</span>
                        <span class="text-[9px] text-accent font-black tracking-tighter uppercase">Cobrado</span>
                      </div>
                    </td>

                    <td class="vp-td">
                      <span class="vp-badge" :class="order.tipo_usuario === 'Agencia' ? 'badge-info' : 'badge-neutral'">
                        {{ order.tipo_usuario || 'Turista' }}
                      </span>
                    </td>
                    <td class="vp-td">
                      <span class="vp-badge" :class="getBadge(order.estado).cls">
                        <span class="vp-badge-dot" :style="{ background: getBadge(order.estado).dot }"></span>
                        {{ getBadge(order.estado).text }}
                      </span>
                    </td>
                    <td class="vp-td" style="text-align:center;">
                      <div class="row-menu-wrapper">
                        <button type="button" aria-label="Acciones del pedido" class="vp-more-btn" @click.stop="toggleMenu(order.id_detalle, $event)">
                          <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="5" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="12" cy="19" r="1.6"/></svg>
                        </button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <!-- MOBILE CARDS -->
            <div class="vp-mobile-cards">
              <div v-for="order in pageRows" :key="'card-'+order.id_detalle" class="vp-order-card">
                  <div class="vp-card-header">
                    <div class="vp-card-product">
                      <div class="vp-card-thumb">
                        <img v-if="order.paquete?.portada" :src="order.paquete.portada" />
                        <span v-else>{{ (order.producto_nombre || 'P').charAt(0) }}</span>
                      </div>
                      <div class="vp-card-meta">
                        <h4 class="vp-card-title">{{ order.producto_nombre }}</h4>
                        <p class="vp-card-ref">TRX-{{ order.id_transaccion }} • {{ fDate(order.fecha_pedido) }}</p>
                      </div>
                    </div>
                    <button type="button" aria-label="Menú del pedido" class="vp-card-menu-btn" @click.stop="toggleMenu(order.id_detalle, $event)">
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="1"/><circle cx="12" cy="5" r="1"/><circle cx="12" cy="19" r="1"/></svg>
                    </button>
                  </div>
                  <div class="vp-card-body">
                    <div class="vp-card-field">
                      <span class="vp-card-label">Cliente:</span>
                      <span class="vp-card-value">{{ order.nombre }}</span>
                    </div>
                    <div v-if="order.envio?.ciudad || order.envio?.direccion" class="vp-card-field">
                      <span class="vp-card-label">Envío:</span>
                      <span class="vp-card-value">
                        {{ [order.envio?.nombre, order.envio?.ciudad, order.envio?.direccion, order.envio?.apto].filter(Boolean).join(' · ') }}
                        <template v-if="order.envio?.telefono"> ({{ order.envio.telefono }})</template>
                      </span>
                    </div>
                    <div class="vp-card-field">
                      <span class="vp-card-label">Ref. Interna:</span>
                      <span class="vp-card-value font-mono text-[11px]">#{{ order.id_detalle }}</span>
                    </div>
                    <div class="vp-card-row">
                      <div class="vp-card-field">
                        <span class="vp-card-label">Cant:</span>
                        <span class="vp-card-value font-black text-accent">×{{ order.cupos ?? 1 }}</span>
                      </div>
                      <div class="vp-card-field">
                        <span class="vp-card-label">Total:</span>
                        <span class="vp-card-value is-price text-text-1 font-black">${{ (order.monto_total || 0).toLocaleString() }}</span>
                      </div>
                    </div>
                    <div class="vp-card-field">
                      <span class="vp-card-label">Tipo:</span>
                      <span class="vp-badge" :class="order.tipo_usuario === 'Agencia' ? 'badge-info' : 'badge-neutral'">{{ order.tipo_usuario || 'Turista' }}</span>
                    </div>
                  </div>
                  <div class="vp-card-footer">
                    <span class="vp-badge" :class="getBadge(order.estado).cls">
                      <span class="vp-badge-dot" :style="{ background: getBadge(order.estado).dot }"></span>
                      {{ getBadge(order.estado).text }}
                    </span>
                    <button v-if="getNext(order.estado)" type="button" class="vp-card-action-btn" @click="actualizarEstado(order, getNext(order.estado))">
                      Avanzar
                    </button>
                  </div>
                </div>
                
                <!-- Empty Card -->
                <div v-if="pageRows.length === 0" class="vp-empty-state">
                  <p class="vp-empty-title">Sin registros</p>
                  <p class="vp-empty-text">No hay pedidos registrados.</p>
                </div>
              </div>

              <!-- Context Menus (Fixed to body via Teleport) -->
              <Teleport v-for="order in pageRows" :key="'menu-'+order.id_detalle" to="body">
                <transition name="menu-fade">
                  <div
                    v-if="activeMenu === order.id_detalle"
                    class="vp-dropdown-fixed"
                    :style="{ top: dropdownPos.top + 'px', right: dropdownPos.right + 'px' }"
                    @click.stop
                  >
                    <p class="vp-dd-header">Gestión de Pedido</p>
                    <button v-if="getNext(order.estado)" type="button" class="vp-dd-item vp-dd-item--accent" @click="actualizarEstado(order, getNext(order.estado))">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M5 12h14M12 5l7 7-7 7"/></svg>
                      Avanzar a "{{ getNext(order.estado) }}"
                    </button>
                    <button v-if="order.estado === 'Entregado'" type="button" class="vp-dd-item vp-dd-item--danger" @click="actualizarEstado(order, 'Devuelto')">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 14l-4-4 4-4"/><path d="M5 10h11a4 4 0 110 8h-1"/></svg>
                      Registrar Devolución
                    </button>
                    <button v-if="order.estado === 'Pendiente de Empaque'" type="button" class="vp-dd-item vp-dd-item--danger" @click="anularPedido(order)">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="m15 9-6 6m0-6 6 6"/></svg>
                      Anular Pedido
                    </button>
                    <div class="vp-dd-divider"></div>
                    <button type="button" class="vp-dd-item" @click="closeMenu">Cerrar</button>
                  </div>
                </transition>
              </Teleport>
            
            <!-- ── PAGINATION ──────────────────────────────────────────── -->
            <div class="vp-pagination">
              <p class="vp-page-info">
                Mostrando <strong>{{ startRow }}–{{ endRow }}</strong> de <strong>{{ totalRows }}</strong> registros
              </p>
              <div class="vp-page-controls">
                <label class="vp-page-label" for="rows-per-page">Filas por página:</label>
                <select v-model="perPage" class="vp-per-page" id="rows-per-page" @change="currentPage = 1">
                  <option :value="5">5</option>
                  <option :value="10">10</option>
                  <option :value="25">25</option>
                  <option :value="50">50</option>
                </select>
                <div class="vp-page-nav">
                  <button class="vp-page-btn" :disabled="currentPage <= 1" @click="currentPage = 1" title="Primera página">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M11 17l-5-5 5-5M18 17l-5-5 5-5"/></svg>
                  </button>
                  <button class="vp-page-btn" :disabled="currentPage <= 1" @click="currentPage--" title="Anterior">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M15 18l-6-6 6-6"/></svg>
                  </button>
                  <span class="vp-page-display">{{ currentPage }} / {{ totalPages }}</span>
                  <button class="vp-page-btn" :disabled="currentPage >= totalPages" @click="currentPage++" title="Siguiente">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M9 18l6-6-6-6"/></svg>
                  </button>
                  <button class="vp-page-btn" :disabled="currentPage >= totalPages" @click="currentPage = totalPages" title="Última página">
                    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M13 17l5-5-5-5M6 17l5-5-5-5"/></svg>
                  </button>
                </div>
              </div>
            </div>

          </div><!-- /vp-surface -->
        </template>
      </main>
    </div><!-- /vp-right -->
  </div><!-- /vp-shell -->
</template>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

/* ═══════════════════════════════════════════════════════════
   DESIGN TOKENS — Dark Provider Theme
═══════════════════════════════════════════════════════════ */
.vp-shell {
  --bg:          #07100d;
  --surface:     #0d1512;
  --surface-2:   #131c18;
  --surface-3:   #192320;
  --sidebar-bg:  #0a120f;
  --border:      #1d2e25;
  --border-2:    #253c2e;
  --accent:      #00d68f;
  --accent-dim:  rgba(0, 214, 143, 0.07);
  --accent-glow: rgba(0, 214, 143, 0.2);
  --text-1:      #dff0e8;
  --text-2:      #7a9b87;
  --text-3:      #3e5a4a;
  --font:        'Inter', system-ui, -apple-system, sans-serif;
  /* Semantic tokens */
  --c-success: #4ade80; --bg-success: rgba(74,222,128,0.08);
  --c-warn:    #fbbf24; --bg-warn:    rgba(251,191,36,0.08);
  --c-info:    #60a5fa; --bg-info:    rgba(96,165,250,0.08);
  --c-error:   #f87171; --bg-error:   rgba(248,113,113,0.08);
  --c-neutral: #9ba8a0; --bg-neutral: rgba(155,168,160,0.08);

  display: flex;
  height: 100vh;
  overflow: hidden;
  background: var(--bg);
  font-family: var(--font);
  color: var(--text-1);
  font-size: 14px;
}

/* ═══ SIDEBAR ════════════════════════════════════════════ */
.vp-sidebar {
  width: 234px;
  min-width: 234px;
  height: 100vh;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  flex-shrink: 0;
}

/* Logo */
.vp-logo {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 18px 18px 16px;
  border-bottom: 1px solid var(--border);
}
.vp-logo-icon {
  width: 34px;
  height: 34px;
  background: var(--accent-dim);
  border: 1px solid rgba(0, 214, 143, 0.14);
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.vp-logo-brand {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text-1);
  line-height: 1;
  margin-bottom: 3px;
}
.vp-logo-role {
  font-size: 9.5px;
  color: var(--text-3);
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

/* Nav */
.vp-nav {
  flex: 1;
  padding: 14px 10px;
  overflow-y: auto;
}
.vp-nav-heading {
  font-size: 9px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--text-3);
  padding: 0 8px;
  margin-bottom: 8px;
}
.vp-nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border-radius: 8px;
  margin-bottom: 2px;
  text-decoration: none;
  color: var(--text-2);
  font-size: 13px;
  font-weight: 500;
  transition: background 0.14s, color 0.14s;
  border-left: 2.5px solid transparent;
  position: relative;
}
.vp-nav-item:hover {
  background: rgba(255, 255, 255, 0.035);
  color: var(--text-1);
}
.vp-nav-item.is-active {
  background: var(--accent-dim);
  color: var(--accent);
  font-weight: 700;
  border-left-color: var(--accent);
}
.vp-nav-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  flex-shrink: 0;
  opacity: 0.75;
}
.vp-nav-item.is-active .vp-nav-icon { opacity: 1; }
.vp-nav-label { flex: 1; }
.vp-nav-badge {
  font-size: 10px;
  font-weight: 800;
  background: var(--accent);
  color: #050e0a;
  border-radius: 10px;
  padding: 1px 6px;
  min-width: 18px;
  text-align: center;
}

/* Sidebar Footer */
.vp-sidebar-footer {
  padding: 14px 12px;
  border-top: 1px solid var(--border);
}
.vp-user-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  background: var(--surface-2);
  border-radius: 9px;
  border: 1px solid var(--border);
}
.vp-user-avatar {
  width: 30px;
  height: 30px;
  border-radius: 7px;
  background: linear-gradient(135deg, var(--accent) 0%, #009966 100%);
  color: #050e0a;
  font-size: 13px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.vp-user-name {
  font-size: 12px;
  font-weight: 700;
  color: var(--text-1);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 130px;
}
.vp-user-role {
  font-size: 10px;
  color: var(--text-3);
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

/* ═══ RIGHT PANEL ════════════════════════════════════════ */
.vp-right {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-width: 0;
}

/* TOP BAR */
.vp-topbar {
  height: 54px;
  display: flex;
  align-items: center;
  padding: 0 22px;
  gap: 18px;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}
.vp-breadcrumbs {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  flex-shrink: 0;
}
.vp-bc-link {
  color: var(--text-2);
  text-decoration: none;
  font-weight: 500;
  transition: color 0.14s;
}
.vp-bc-link:hover { color: var(--text-1); }
.vp-bc-sep { color: var(--text-3); display: flex; align-items: center; }
.vp-bc-current { color: var(--text-1); font-weight: 600; }

.vp-topbar-search {
  flex: 1;
  max-width: 360px;
  margin: 0 auto;
  position: relative;
  display: flex;
  align-items: center;
}
.vp-topbar-search svg {
  position: absolute;
  left: 11px;
  color: var(--text-3);
  pointer-events: none;
}
.vp-topbar-input {
  width: 100%;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 7px 12px 7px 34px;
  font-size: 12.5px;
  color: var(--text-1);
  outline: none;
  font-family: var(--font);
  transition: border-color 0.18s;
}
.vp-topbar-input::placeholder { color: var(--text-3); }
.vp-topbar-input:focus { border-color: var(--accent); }

.vp-topbar-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}
.vp-icon-btn {
  width: 32px;
  height: 32px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 7px;
  color: var(--text-2);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.14s;
}
.vp-icon-btn:hover { background: var(--surface-3); color: var(--text-1); }
.vp-avatar-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--accent) 0%, #009966 100%);
  color: #050e0a;
  font-size: 12.5px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
}

/* ═══ CANVAS ════════════════════════════════════════════ */
.vp-canvas {
  flex: 1;
  overflow-y: auto;
  padding: 22px;
  background: var(--bg);
}

/* Loading */
.vp-loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  height: 300px;
  color: var(--text-2);
  font-size: 13px;
  font-weight: 500;
}
.vp-spinner {
  width: 30px;
  height: 30px;
  border: 2px solid var(--border-2);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: vp-spin 0.75s linear infinite;
}
@keyframes vp-spin { to { transform: rotate(360deg); } }

/* ═══ SURFACE ════════════════════════════════════════════ */
.vp-surface {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  box-shadow: 0 4px 28px rgba(0, 0, 0, 0.28), 0 1px 0 rgba(255, 255, 255, 0.015) inset;
  overflow: hidden;
}

/* VIEW HEADER */
.vp-view-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 22px 26px;
  border-bottom: 1px solid var(--border);
  gap: 14px;
}
.vp-view-title {
  font-size: 19px;
  font-weight: 700;
  color: var(--text-1);
  letter-spacing: -0.025em;
  margin-bottom: 3px;
}
.vp-view-subtitle {
  font-size: 12px;
  color: var(--text-2);
  font-weight: 400;
}
.vp-btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: var(--accent);
  color: #05100d;
  border: none;
  border-radius: 8px;
  padding: 9px 16px;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
  font-family: var(--font);
  transition: transform 0.15s, box-shadow 0.15s;
  white-space: nowrap;
  flex-shrink: 0;
}
.vp-btn-primary:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 18px var(--accent-glow);
}
.vp-btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  transform: none;
  box-shadow: none;
}

.vp-btn-secondary {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: var(--surface-2);
  color: var(--text-1);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 9px 16px;
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
  font-family: var(--font);
  transition: all 0.15s;
  white-space: nowrap;
  flex-shrink: 0;
}
.vp-btn-secondary:hover:not(:disabled) {
  background: var(--surface-3);
  border-color: var(--border-2);
  transform: translateY(-1px);
}
.vp-btn-secondary:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

/* FILTER BAR */
.vp-filter-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 22px;
  border-bottom: 1px solid var(--border);
  gap: 14px;
  flex-wrap: wrap;
  min-height: 50px;
}

/* Tabs */
.vp-tabs {
  display: flex;
  align-items: stretch;
  overflow-x: auto;
  scrollbar-width: none;
  flex-wrap: nowrap;
}
.vp-tabs::-webkit-scrollbar { display: none; }

.vp-tab {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 13px 15px 12px;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--text-2);
  background: none;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  font-family: var(--font);
  transition: all 0.14s;
  white-space: nowrap;
  position: relative;
  top: 1px;
}
.vp-tab.is-active {
  color: var(--accent);
  font-weight: 700;
  border-bottom-color: var(--accent);
}
.vp-tab-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 20px;
  font-size: 10px;
  font-weight: 700;
  padding: 1px 7px;
  color: var(--text-2);
  min-width: 20px;
  transition: all 0.14s;
}
.vp-tab.is-active .vp-tab-count {
  background: var(--accent-dim);
  border-color: rgba(0, 214, 143, 0.18);
  color: var(--accent);
}

/* Search Box */
.vp-search-box {
  display: flex;
  align-items: center;
  gap: 7px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 6px 10px;
  width: 250px;
  flex-shrink: 0;
  transition: border-color 0.18s;
}
.vp-search-box:focus-within { border-color: rgba(0,214,143,0.4); }
.vp-search-box svg { color: var(--text-3); flex-shrink: 0; }
.vp-search-input {
  flex: 1;
  background: none;
  border: none;
  outline: none;
  font-size: 12px;
  color: var(--text-1);
  font-family: var(--font);
  min-width: 0;
}
.vp-search-input::placeholder { color: var(--text-3); }
.vp-clear-search {
  background: none;
  border: none;
  color: var(--text-3);
  cursor: pointer;
  display: flex;
  padding: 2px;
  transition: color 0.14s;
  flex-shrink: 0;
}
.vp-clear-search:hover { color: var(--c-error); }

/* ═══ TABLE ══════════════════════════════════════════════ */
.vp-table-wrap { overflow-x: auto; }
.vp-table {
  width: 100%;
  border-collapse: collapse;
  min-width: 780px;
}

.vp-th {
  padding: 10px 18px;
  font-size: 10.5px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.065em;
  color: var(--text-2);
  text-align: left;
  background: var(--surface-2);
  border-bottom: 1px solid var(--border);
  white-space: nowrap;
  user-select: none;
}
.vp-th--sort { cursor: pointer; }
.vp-th--sort:hover { color: var(--text-1); }
.vp-th--sort > span:first-child {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.vp-sort-icon {
  display: inline-flex;
  color: var(--text-3);
  transition: color 0.14s;
}
.vp-sort-icon.--active { color: var(--accent); }
.vp-sort-icon.--active.--asc svg { transform: scaleY(-1); }

.vp-row {
  border-bottom: 1px solid var(--border);
  transition: background 0.11s;
}
.vp-row:last-child { border-bottom: none; }
.vp-row:hover { background: rgba(0, 214, 143, 0.022); }

.vp-td {
  padding: 15px 18px;
  vertical-align: middle;
}

/* Product cell */
.vp-cell-product {
  display: flex;
  align-items: center;
  gap: 11px;
}
.vp-thumb {
  width: 38px;
  height: 38px;
  border-radius: 8px;
  overflow: hidden;
  background: var(--surface-3);
  border: 1px solid var(--border);
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.vp-thumb img { width: 100%; height: 100%; object-fit: cover; }
.vp-thumb-fallback {
  font-size: 15px;
  font-weight: 800;
  color: var(--accent);
}
.vp-product-text { min-width: 0; }
.vp-product-name {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-1);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 170px;
}
.vp-product-pkg {
  display: block;
  font-size: 11px;
  color: var(--text-3);
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 170px;
}

/* Cell variants */
.vp-cell-primary {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-1);
}
.vp-cell-secondary {
  display: block;
  font-size: 11px;
  color: var(--text-2);
  margin-top: 2px;
}
.vp-cell-mono {
  font-size: 11.5px;
  font-family: 'Fira Code', 'Cascadia Code', ui-monospace, monospace;
  color: var(--accent);
  background: var(--accent-dim);
  padding: 3px 8px;
  border-radius: 5px;
  white-space: nowrap;
}
.vp-cell-qty {
  display: inline-flex;
  align-items: center;
  font-size: 12px;
  font-weight: 700;
  color: var(--text-2);
  background: var(--surface-2);
  border: 1px solid var(--border);
  padding: 3px 9px;
  border-radius: 5px;
}

/* ═══ BADGES ══════════════════════════════════════════════ */
.vp-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 20px;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
  letter-spacing: 0.01em;
}
.vp-badge-dot {
  width: 5.5px;
  height: 5.5px;
  border-radius: 50%;
  flex-shrink: 0;
}
.badge-success { background: var(--bg-success); color: var(--c-success); }
.badge-llegó   { background: rgba(45,212,191,0.08); color: #2dd4bf; border: 1px solid rgba(45,212,191,0.2); }
.badge-warn    { background: var(--bg-warn);    color: var(--c-warn); }
.badge-info    { background: var(--bg-info);    color: var(--c-info); }
.badge-error   { background: var(--bg-error);   color: var(--c-error); }
.badge-neutral { background: var(--bg-neutral); color: var(--c-neutral); }

/* ═══ ROW ACTIONS ════════════════════════════════════════ */
.row-menu-wrapper { display: inline-flex; align-items: center; justify-content: center; }
.vp-more-btn {
  width: 30px;
  height: 30px;
  border-radius: 7px;
  background: none;
  border: 1px solid transparent;
  color: var(--text-3);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.14s;
}
.vp-more-btn:hover {
  background: var(--surface-2);
  border-color: var(--border);
  color: var(--text-1);
}

/* Dropdown — renderizado via Teleport en body, position:fixed
   IMPORTANTE: No usar var() aquí, el elemento vive fuera de .vp-shell */
.vp-dropdown-fixed {
  position: fixed;
  width: 224px;
  background: #131c18;
  border: 1px solid #253c2e;
  border-radius: 10px;
  box-shadow: 0 12px 40px rgba(0,0,0,0.6), 0 2px 10px rgba(0,0,0,0.3);
  z-index: 9999;
  overflow: hidden;
  padding: 4px;
  font-family: 'Inter', system-ui, -apple-system, sans-serif;
  color: #dff0e8;
}
.vp-dd-item {
  display: flex;
  align-items: center;
  gap: 9px;
  width: 100%;
  padding: 9px 11px;
  background: none;
  border: none;
  border-radius: 7px;
  cursor: pointer;
  font-size: 12.5px;
  font-weight: 500;
  color: #dff0e8;
  font-family: 'Inter', system-ui, -apple-system, sans-serif;
  text-align: left;
  transition: background 0.11s;
}
.vp-dd-item:hover { background: #192320; }
.vp-dd-item--accent { color: #00d68f; }
.vp-dd-item--accent:hover { background: rgba(0,214,143,0.07); }
.vp-dd-item--danger { color: #f87171; }
.vp-dd-item--danger:hover { background: rgba(248,113,113,0.08); }
.vp-dd-divider { height: 1px; background: #1d2e25; margin: 3px 4px; }

.menu-fade-enter-active, .menu-fade-leave-active { transition: opacity 0.11s, transform 0.11s; }
.menu-fade-enter-from, .menu-fade-leave-to { opacity: 0; transform: translateY(-4px) scale(0.97); }

/* ═══ EMPTY STATE ════════════════════════════════════════ */
.vp-empty-row td { padding: 0; }
.vp-empty-state { padding: 56px 24px; text-align: center; }
.vp-empty-icon-wrap {
  width: 52px;
  height: 52px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 14px;
  color: var(--text-3);
}
.vp-empty-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-1);
  margin-bottom: 5px;
}
.vp-empty-text { font-size: 12px; color: var(--text-2); }

/* ═══ PAGINATION ══════════════════════════════════════════ */
.vp-pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 13px 22px;
  border-top: 1px solid var(--border);
  gap: 14px;
  flex-wrap: wrap;
}
.vp-page-info { font-size: 12px; color: var(--text-2); }
.vp-page-info strong { color: var(--text-1); font-weight: 600; }
.vp-page-controls { display: flex; align-items: center; gap: 10px; }
.vp-page-label { font-size: 12px; color: var(--text-2); white-space: nowrap; }
.vp-per-page {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 5px 26px 5px 9px;
  font-size: 12px;
  color: var(--text-1);
  outline: none;
  cursor: pointer;
  font-family: var(--font);
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10' viewBox='0 0 24 24' fill='none' stroke='%237a9b87' stroke-width='2.5'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 7px center;
}
.vp-per-page:hover { border-color: var(--border-2); }

/* Month Selector */
.vp-month-selector {
  display: flex;
  align-items: center;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 0 4px;
  transition: border-color 0.18s;
  height: 34px;
}
.vp-month-selector:focus-within { border-color: var(--accent); }
.vp-month-select {
  background: none;
  border: none;
  color: var(--text-1);
  font-size: 12.5px;
  font-weight: 600;
  padding: 4px 28px 4px 10px;
  outline: none;
  cursor: pointer;
  font-family: var(--font);
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%2300d68f' stroke-width='2.5'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 8px center;
  min-width: 150px;
}
.vp-month-select option {
  background: var(--surface-2);
  color: var(--text-1);
}

.vp-page-nav { display: flex; align-items: center; gap: 3px; }
.vp-page-btn {
  width: 30px;
  height: 30px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 7px;
  color: var(--text-2);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.14s;
}
.vp-page-btn:hover:not(:disabled) {
  background: var(--surface-3);
  color: var(--text-1);
  border-color: var(--border-2);
}
.vp-page-btn:disabled { opacity: 0.3; cursor: not-allowed; }
.vp-page-display {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-1);
  padding: 0 10px;
  min-width: 56px;
  text-align: center;
}

/* ═══ SCROLLBARS ══════════════════════════════════════════ */
.vp-canvas::-webkit-scrollbar { width: 5px; }
.vp-canvas::-webkit-scrollbar-track { background: transparent; }
.vp-canvas::-webkit-scrollbar-thumb { background: var(--border-2); border-radius: 10px; }
.vp-table-wrap::-webkit-scrollbar { height: 4px; }
.vp-table-wrap::-webkit-scrollbar-track { background: transparent; }
.vp-table-wrap::-webkit-scrollbar-thumb { background: var(--border); border-radius: 10px; }

/* Filters Toggle Button */
.vp-filters-toggle {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 8px 14px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-2);
  cursor: pointer;
  transition: all 0.2s;
  position: relative;
  font-family: var(--font);
}
.vp-filters-toggle:hover {
  background: var(--surface-3);
  color: var(--text-1);
  border-color: var(--border-2);
}
.vp-filters-toggle.is-active {
  background: var(--accent-dim);
  border-color: var(--accent);
  color: var(--accent);
}
.vp-filters-dot {
  position: absolute;
  top: -4px;
  right: -4px;
  width: 8px;
  height: 8px;
  background: var(--accent);
  border-radius: 50%;
  border: 2px solid var(--surface);
  box-shadow: 0 0 8px var(--accent-glow);
}

/* Advanced Filters Panel */
.vp-advanced-filters {
  background: var(--surface-2);
  border-bottom: 1px solid var(--border);
  padding: 18px 24px;
}
.vp-af-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
  align-items: flex-end;
}
.vp-af-col {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.vp-af-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--text-3);
  letter-spacing: 0.05em;
}
.vp-af-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.vp-af-sep {
  font-size: 11px;
  color: var(--text-3);
}
.vp-af-input {
  flex: 1;
  background: var(--surface-3);
  border: 1px solid var(--border);
  border-radius: 7px;
  padding: 8px 10px;
  font-size: 12px;
  color: var(--text-1);
  outline: none;
  font-family: var(--font);
  transition: all 0.2s;
  min-width: 0;
}
.vp-af-input:focus {
  border-color: var(--accent);
  background: rgba(0,214,143,0.03);
}
.vp-af-input::-webkit-calendar-picker-indicator {
  filter: invert(0.8) sepia(1) saturate(5) hue-rotate(100deg);
  cursor: pointer;
}

.vp-af-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  justify-content: flex-end;
}
.vp-af-clear {
  background: none;
  border: none;
  color: var(--text-3);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: color 0.14s;
}
.vp-af-clear:hover { color: var(--c-error); }
.vp-af-close {
  background: var(--border);
  border: 1px solid var(--border-2);
  color: var(--text-2);
  font-size: 12px;
  font-weight: 600;
  padding: 7px 14px;
  border-radius: 7px;
  cursor: pointer;
  transition: all 0.14s;
}
.vp-af-close:hover { background: var(--border-2); color: var(--text-1); }

/* Transitions */
.filter-slide-enter-active, .filter-slide-leave-active { transition: all 0.25s ease; }
.filter-slide-enter-from, .filter-slide-leave-to { opacity: 0; transform: translateY(-10px); }

/* ═══ RESPONSIVE ══════════════════════════════════════════ */
@media (max-width: 860px) {
  .vp-sidebar {
    position: fixed;
    top: 0;
    left: -260px;
    bottom: 0;
    z-index: 2000;
    transition: left 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 20px 0 50px rgba(0,0,0,0.5);
  }
  .vp-sidebar.is-mobile-open {
    left: 0;
  }
  .vp-sidebar-overlay {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(0,0,0,0.6);
    backdrop-filter: blur(4px);
    z-index: 1999;
  }
  .vp-topbar-search { display: none; }
  .vp-mobile-menu-btn {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 38px;
    height: 38px;
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 10px;
    color: var(--text-1);
    margin-right: 12px;
    cursor: pointer;
  }
}

@media (min-width: 861px) {
  .vp-sidebar-overlay, .vp-mobile-menu-btn { display: none; }
}

@media (max-width: 768px) {
  .vp-table-wrap { display: none; }
  .vp-mobile-cards { display: block; }
  
  /* Cards Styles */
  .vp-order-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    margin-bottom: 12px;
    padding: 14px;
    position: relative;
  }
  .vp-card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 12px;
    border-bottom: 1px solid var(--border);
    padding-bottom: 12px;
  }
  .vp-card-product { display: flex; gap: 12px; align-items: center; }
  .vp-card-thumb {
    width: 42px;
    height: 42px;
    border-radius: 8px;
    background: var(--surface-2);
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    color: var(--accent);
    font-size: 16px;
    border: 1px solid var(--border);
  }
  .vp-card-thumb img { width: 100%; height: 100%; object-fit: cover; }
  .vp-card-title { font-size: 14px; font-weight: 700; color: var(--text-1); margin: 0; }
  .vp-card-ref { font-size: 11px; color: var(--text-3); margin: 2px 0 0; }
  .vp-card-menu-btn { background: none; border: none; color: var(--text-2); cursor: pointer; padding: 4px; }
  
  .vp-card-body { display: flex; flex-direction: column; gap: 8px; margin-bottom: 14px; }
  .vp-card-field { display: flex; justify-content: space-between; align-items: center; }
  .vp-card-row { display: flex; gap: 20px; }
  .vp-card-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-3); font-weight: 700; }
  .vp-card-value { font-size: 13px; color: var(--text-2); font-weight: 600; }

  .vp-card-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 12px;
    border-top: 1px solid var(--border);
  }
  .vp-card-action-btn {
    background: var(--accent-dim);
    color: var(--accent);
    border: 1px solid var(--accent);
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    text-transform: uppercase;
  }
}

@media (min-width: 769px) {
  .vp-mobile-cards { display: none; }
}

@media (max-width: 640px) {
  .vp-canvas { padding: 12px; }
  .vp-view-header { flex-direction: column; align-items: stretch; gap: 16px; }
  .vp-view-header-right { flex-direction: column; align-items: stretch; }
  .vp-export-selector { width: 100%; justify-content: space-between; }
  .vp-filter-bar { flex-direction: column; align-items: stretch; padding: 12px 14px; }
  
  .vp-tabs-container {
    overflow-x: auto;
    max-width: 100vw;
    margin: 0 -12px;
    padding: 10px 12px;
    -webkit-overflow-scrolling: touch;
    scroll-behavior: smooth;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
  }
  .vp-tabs-container::-webkit-scrollbar { display: none; }
  .vp-tabs { 
    width: max-content;
    flex-wrap: nowrap;
    display: flex;
    gap: 8px; 
  }
  .vp-tab {
    padding: 8px 16px;
    background: var(--surface-2);
    border: 1px solid var(--border) !important;
    border-radius: 20px;
    font-size: 13px;
    top: 0;
    height: 36px;
    display: flex;
    align-items: center;
    transition: all 0.2s;
  }
  .vp-tab.is-active {
    background: var(--accent-dim);
    border-color: var(--accent) !important;
    color: var(--accent);
    box-shadow: 0 4px 12px var(--accent-glow);
  }
  .vp-tab-count {
    background: var(--surface-3);
    margin-left: 6px;
    padding: 2px 8px;
    font-size: 11px;
    border-radius: 10px;
  }
  .vp-tab.is-active .vp-tab-count {
    background: var(--accent);
    color: var(--bg);
  }
  
  .vp-month-selector { width: 100%; }
  .vp-search-box { width: 100%; }
  .vp-filters-toggle { 
    width: 100%; 
    justify-content: center;
    height: 40px;
  }
  
  .vp-af-grid { grid-template-columns: 1fr; }
  .vp-af-actions { flex-direction: column; align-items: stretch; }
  
  .vp-pagination { flex-direction: column; align-items: center; text-align: center; gap: 16px; }
  .vp-page-controls { flex-direction: column; width: 100%; }
  .vp-page-nav { width: 100%; justify-content: space-between; }
}
</style>
