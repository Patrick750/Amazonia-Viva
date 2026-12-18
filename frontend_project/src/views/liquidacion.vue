<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import axios from '@/api/axios';
import { formatearFechaHoraColombia, hoyEnColombia } from '@/utils/fechaColombia';

// ── Estado global ─────────────────────────────────────────────────────────────
const cargando        = ref(true);
const saldos          = ref(null);
const errorSaldos     = ref('');

// ── Movimientos ───────────────────────────────────────────────────────────────
const movimientos     = ref([]);
const paginacion      = ref({ page: 1, page_size: 15, total_count: 0, total_pages: 1 });
const cargandoMovs    = ref(false);
const errorMovs       = ref('');
const filtroTipo      = ref('todos');
const filtroDesde     = ref('');
const filtroHasta     = ref('');
const activeTab       = ref('movimientos'); // 'movimientos' o 'retiros'

// ── Retiros ──────────────────────────────────────────────────────────────────
const retiros         = ref([]);
const cargandoRetiros = ref(false);
const errorRetiros    = ref('');

// ── Modal Retiro ──────────────────────────────────────────────────────────────
const showRetiroModal  = ref(false);
const retiroMonto      = ref('');
const retiroMetodo     = ref('');
const retiroDatos      = ref({ banco: '', cuenta: '', tipo_cuenta: 'ahorros', titular: '', numero: '' });
const retiroProcesando = ref(false);
const retiroExito      = ref(null);
const retiroError      = ref('');
let retiroTimer        = null;

// ── Exportar ──────────────────────────────────────────────────────────────────
const exportando        = ref(false);
const errorExport       = ref('');
const showExportMobile  = ref(false);
const showExportDesktop = ref(false);
const exportMenuRef     = ref(null);

// ── Helpers ───────────────────────────────────────────────────────────────────
const COP = (v) =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(Number(v) || 0);

const formatFecha = (iso) => formatearFechaHoraColombia(iso);

function extraerError(e, fallback) {
  const data = e?.response?.data;
  if (!data) return fallback;
  if (typeof data === 'string') return data;
  if (typeof data.error === 'string') return data.error;
  if (Array.isArray(data.error) && data.error.length) return String(data.error[0]);
  if (typeof data.detail === 'string') return data.detail;
  for (const key of ['datos_bancarios', 'monto', 'metodo', 'non_field_errors']) {
    const val = data[key];
    if (typeof val === 'string') return val;
    if (Array.isArray(val) && val.length) return String(val[0]);
  }
  const firstKey = Object.keys(data)[0];
  if (firstKey) {
    const val = data[firstKey];
    if (typeof val === 'string') return val;
    if (Array.isArray(val) && val.length) return String(val[0]);
  }
  return fallback;
}

const parseMontoRaw = (valor) => {
  const raw = String(valor ?? '').trim().replace(/\s+/g, '');
  if (!raw) return NaN;
  let normalizado = raw;
  if (raw.includes(',') && raw.includes('.')) {
    normalizado = raw.replace(/\./g, '').replace(',', '.');
  } else if (raw.includes(',')) {
    normalizado = raw.replace(',', '.');
  }
  if (!/^\d+(\.\d+)?$/.test(normalizado)) return NaN;
  const num = Number(normalizado);
  return Number.isFinite(num) ? num : NaN;
};

const paginasVisibles = computed(() => {
  const total = Math.max(1, Number(paginacion.value.total_pages) || 1);
  const actual = Math.min(Math.max(1, Number(paginacion.value.page) || 1), total);
  const maxBotones = Math.min(total, 5);
  let inicio = Math.max(1, actual - Math.floor(maxBotones / 2));
  let fin = inicio + maxBotones - 1;
  if (fin > total) {
    fin = total;
    inicio = Math.max(1, fin - maxBotones + 1);
  }
  const paginas = [];
  for (let p = inicio; p <= fin; p++) paginas.push(p);
  return paginas;
});

// ── Carga de saldos ───────────────────────────────────────────────────────────
async function cargarSaldos() {
  cargando.value = true;
  errorSaldos.value = '';
  try {
    const { data } = await axios.get('api/liquidacion/saldos/');
    saldos.value = data;
  } catch (e) {
    errorSaldos.value = extraerError(e, 'No se pudieron cargar los saldos.');
  } finally {
    cargando.value = false;
  }
}

// ── Carga de movimientos ──────────────────────────────────────────────────────
async function cargarMovimientos(page = 1) {
  cargandoMovs.value = true;
  errorMovs.value = '';
  try {
    const params = {
      page,
      page_size: paginacion.value.page_size,
      tipo: filtroTipo.value,
    };
    if (filtroDesde.value) params.fecha_desde = filtroDesde.value;
    if (filtroHasta.value) params.fecha_hasta = filtroHasta.value;
    const { data } = await axios.get('api/liquidacion/movimientos/', { params });
    movimientos.value  = data.movimientos;
    paginacion.value   = data.pagination;
  } catch (e) {
    errorMovs.value = extraerError(e, 'No se pudieron cargar los movimientos.');
  } finally {
    cargandoMovs.value = false;
  }
}

async function cargarRetiros() {
  cargandoRetiros.value = true;
  errorRetiros.value = '';
  try {
    const { data } = await axios.get('api/liquidacion/retiros/');
    retiros.value = data;
  } catch (e) {
    errorRetiros.value = extraerError(e, 'No se pudo cargar el historial de retiros.');
  } finally {
    cargandoRetiros.value = false;
  }
}

function aplicarFiltros() { cargarMovimientos(1); }

function irPagina(p) {
  if (p < 1 || p > paginacion.value.total_pages) return;
  cargarMovimientos(p);
}

const cerrarMenusExport = (event) => {
  if (showExportDesktop.value && exportMenuRef.value && !exportMenuRef.value.contains(event.target)) {
    showExportDesktop.value = false;
  }
};

const manejarEscapeExport = (event) => {
  if (event.key === 'Escape') {
    showExportDesktop.value = false;
    showExportMobile.value = false;
  }
};

onMounted(() => {
  cargarSaldos();
  cargarMovimientos();
  cargarRetiros();
  document.addEventListener('click', cerrarMenusExport);
  document.addEventListener('keydown', manejarEscapeExport);
});

onUnmounted(() => {
  if (retiroTimer) {
    clearTimeout(retiroTimer);
    retiroTimer = null;
  }
  document.removeEventListener('click', cerrarMenusExport);
  document.removeEventListener('keydown', manejarEscapeExport);
});

// ── Retiro ────────────────────────────────────────────────────────────────────
function abrirRetiro() {
  if (retiroTimer) {
    clearTimeout(retiroTimer);
    retiroTimer = null;
  }
  retiroMonto.value     = '';
  retiroMetodo.value    = '';
  retiroDatos.value     = { banco: '', cuenta: '', tipo_cuenta: 'ahorros', titular: '', numero: '' };
  retiroExito.value     = null;
  retiroError.value     = '';
  showRetiroModal.value = true;
}

function cerrarRetiro() {
  if (retiroTimer) {
    clearTimeout(retiroTimer);
    retiroTimer = null;
  }
  showRetiroModal.value = false;
}

function seleccionarMetodo(id) {
  const anteriorEsBanco = retiroMetodo.value === 'transferencia_bancaria';
  const nuevoEsBanco = id === 'transferencia_bancaria';
  if (anteriorEsBanco !== nuevoEsBanco) {
    retiroDatos.value.cuenta = '';
  }
  if (nuevoEsBanco && !retiroDatos.value.tipo_cuenta) {
    retiroDatos.value.tipo_cuenta = 'ahorros';
  }
  retiroMetodo.value = id;
  retiroError.value = '';
}

async function confirmarRetiro() {
  retiroError.value = '';
  const monto = parseMontoRaw(retiroMonto.value);
  if (!Number.isFinite(monto) || monto <= 0) {
    retiroError.value = 'Ingresa un monto válido.';
    return;
  }
  if (Math.abs(monto * 100 - Math.round(monto * 100)) > 1e-6) {
    retiroError.value = 'El monto solo puede tener hasta 2 decimales.';
    return;
  }
  const disponible = Number(saldos.value?.saldo_disponible || 0);
  if (monto > disponible) {
    retiroError.value = 'El monto supera tu saldo disponible.';
    return;
  }
  if (!retiroMetodo.value) {
    retiroError.value = 'Selecciona un método de retiro.';
    return;
  }

  const titular = (retiroDatos.value.titular || '').trim();
  const numero = (retiroDatos.value.numero || '').trim();
  const cuenta = (retiroDatos.value.cuenta || '').trim();
  const banco = (retiroDatos.value.banco || '').trim();
  const tipoCuenta = (retiroDatos.value.tipo_cuenta || '').trim();

  let datosBancarios;
  if (retiroMetodo.value === 'transferencia_bancaria') {
    if (!banco || !cuenta || !['ahorros', 'corriente'].includes(tipoCuenta) || !titular || !numero) {
      retiroError.value = 'Completa banco, cuenta, tipo de cuenta, titular y número de documento.';
      return;
    }
    datosBancarios = { banco, cuenta, tipo_cuenta: tipoCuenta, titular, numero };
  } else {
    if (!/^\d{10}$/.test(cuenta)) {
      retiroError.value = 'Ingresa un número de celular válido de 10 dígitos.';
      return;
    }
    if (!titular || !numero) {
      retiroError.value = 'Completa el nombre completo y el número de documento del titular.';
      return;
    }
    datosBancarios = { cuenta, titular, numero };
  }

  retiroProcesando.value = true;
  try {
    const { data } = await axios.post('api/liquidacion/solicitar-retiro/', {
      monto: monto.toFixed(2),
      metodo: retiroMetodo.value,
      datos_bancarios: datosBancarios,
    });
    retiroExito.value = data;
    cargarSaldos();
    cargarRetiros();
    retiroTimer = setTimeout(() => {
      cerrarRetiro();
    }, 3500);
  } catch (e) {
    retiroError.value = extraerError(e, 'Error al procesar el retiro.');
  } finally {
    retiroProcesando.value = false;
  }
}

// ── Exportar ──────────────────────────────────────────────────────────────────
function toggleMenuExport() {
  if (window.innerWidth < 640) {
    showExportMobile.value = true;
  } else {
    showExportDesktop.value = !showExportDesktop.value;
  }
}

async function exportarReporte(formato = 'csv') {
  exportando.value = true;
  errorExport.value = '';
  showExportDesktop.value = false;
  showExportMobile.value = false;
  try {
    const params = { tipo: filtroTipo.value, formato };
    if (filtroDesde.value) params.fecha_desde = filtroDesde.value;
    if (filtroHasta.value) params.fecha_hasta = filtroHasta.value;

    const response = await axios.get('api/liquidacion/exportar/', {
      params,
      responseType: 'blob',
    });

    const mimes = {
      csv: 'text/csv;charset=utf-8;',
      excel: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      pdf: 'application/pdf',
    };

    const blobType = formato === 'xls' || formato === 'excel' ? mimes.excel : (formato === 'pdf' ? mimes.pdf : mimes.csv);
    const url = URL.createObjectURL(new Blob([response.data], { type: blobType }));
    const a = document.createElement('a');
    const ext = (formato === 'xls' || formato === 'excel') ? 'xlsx' : (formato === 'pdf' ? 'pdf' : 'csv');
    a.href = url;
    a.download = `movimientos_amazonia_${hoyEnColombia()}.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (e) {
    if (e?.response?.data instanceof Blob) {
      try {
        const texto = await e.response.data.text();
        const json = JSON.parse(texto);
        errorExport.value = json.error || json.detail || 'No se pudo exportar el reporte.';
      } catch {
        errorExport.value = 'No se pudo exportar el reporte.';
      }
    } else {
      errorExport.value = extraerError(e, 'No se pudo exportar el reporte.');
    }
  } finally {
    exportando.value = false;
  }
}

// ── Clases de tipo de movimiento ──────────────────────────────────────────────
const tipoClases = {
  ingreso:   'text-emerald-400 bg-emerald-500/10 border-emerald-500/25',
  pendiente: 'text-amber-400  bg-amber-500/10  border-amber-500/25',
  reembolso: 'text-red-400    bg-red-500/10    border-red-500/25',
};
const tipoLabel = { ingreso: 'Ingreso', pendiente: 'Pendiente', reembolso: 'Reembolso' };
const tipoIcono = {
  ingreso:   'M5 10l7-7 7 7M12 3v18',
  pendiente: 'M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z',
  reembolso: 'M19 14l-7 7-7-7M12 21V3',
};

const estadoRetiroClase = (estado) => {
  if (estado === 'Pagado' || estado === 'Aprobado') {
    return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/25';
  }
  if (estado === 'Rechazado' || estado === 'Cancelado') {
    return 'text-red-400 bg-red-500/10 border-red-500/25';
  }
  return 'text-amber-400 bg-amber-500/10 border-amber-500/25';
};

const filtroLabels = { 
  todos:     'Todos', 
  ingreso:   'Ingresos', 
  pendiente: 'Pendientes', 
  reembolso: 'Reembolsos' 
};

// Icono de método de retiro
const metodoIconos = {
  transferencia_bancaria: 'M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 0 0 3-3V8a3 3 0 0 0-3-3H6a3 3 0 0 0-3 3v8a3 3 0 0 0 3 3z',
  nequi:   'M12 18h.01M8 21h8a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2z',
  daviplata:'M12 18h.01M8 21h8a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2z',
};
</script>

<template>
  <div class="min-h-screen bg-[#0a1a0f] text-white font-sans">

    <!-- ── HERO ─────────────────────────────────────────────────────────── -->
    <section class="relative pt-28 pb-10 overflow-hidden">
      <div class="absolute inset-0 bg-gradient-to-b from-[#0a1f12] via-[#0a1a0f] to-[#0a1a0f]"></div>
      <div class="absolute top-20 left-1/3 w-80 h-80 rounded-full bg-emerald-500/5 blur-3xl pointer-events-none"></div>
      <div class="absolute bottom-0 right-1/4 w-64 h-64 rounded-full bg-teal-400/4 blur-3xl pointer-events-none"></div>

      <div class="relative z-10 max-w-6xl mx-auto px-6">
        <div class="inline-flex items-center gap-2 bg-emerald-500/10 border border-emerald-400/20 text-emerald-300 text-[11px] font-bold uppercase tracking-widest px-4 py-1.5 rounded-full mb-6">
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 0 0 3-3V8a3 3 0 0 0-3-3H6a3 3 0 0 0-3 3v8a3 3 0 0 0 3 3z"/>
          </svg>
          Billetera Virtual
        </div>
        <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div>
            <router-link
              to="/panel/dashboard"
              class="group inline-flex items-center gap-2 text-[10px] font-bold text-emerald-500/80 hover:text-emerald-400 mb-3 transition-all tracking-widest uppercase"
            >
              <svg class="w-3.5 h-3.5 transform group-hover:-translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.5">
                <path stroke-linecap="round" stroke-linejoin="round" d="M10 19l-7-7m0 0l7-7m-7 7h18"/>
              </svg>
              Volver al Dashboard
            </router-link>
            <h1 class="text-4xl sm:text-5xl font-black text-white leading-tight mb-2">Liquidación</h1>
            <p class="text-white/45 text-base max-w-lg">Gestiona tus saldos, solicita retiros y consulta el historial de movimientos financieros.</p>
          </div>
          <!-- Botón retiro y volver -->
          <div class="flex items-center gap-3">
            <template v-if="saldos && saldos.saldo_disponible > 0">
              <button
                @click="abrirRetiro"
                class="flex items-center gap-2.5 px-6 py-3.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-black font-black text-sm transition-all shadow-xl shadow-emerald-500/25 hover:scale-105 flex-shrink-0"
              >
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.5">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 6v12m-3-2.818l.879.659c1.171.879 3.07.879 4.242 0 1.172-.879 1.172-2.303 0-3.182C13.536 12.219 12.768 12 12 12c-.725 0-1.45-.22-2.003-.659-1.106-.879-1.106-2.303 0-3.182s2.9-.879 4.006 0l.415.33M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                </svg>
                Solicitar Retiro
              </button>
            </template>
          </div>
        </div>
      </div>
    </section>

    <!-- ── CONTENIDO PRINCIPAL ────────────────────────────────────────────── -->
    <main class="max-w-6xl mx-auto px-6 pb-28 space-y-8 relative z-10">

      <!-- ── SKELETON LOADING ─────────────────────────────────────────── -->
      <div v-if="cargando" class="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div v-for="i in 3" :key="i"
          class="bg-white/5 rounded-2xl border border-white/8 p-6 animate-pulse h-36 relative overflow-hidden">
          <div class="shimmer absolute inset-0 rounded-2xl"></div>
          <div class="h-3 bg-white/8 rounded w-1/2 mb-4"></div>
          <div class="h-8 bg-white/10 rounded w-3/4 mb-2"></div>
          <div class="h-2 bg-white/6 rounded w-2/3"></div>
        </div>
      </div>

      <!-- ── ERROR ─────────────────────────────────────────────────────── -->
      <div v-else-if="errorSaldos"
        class="bg-red-500/10 border border-red-500/20 rounded-2xl p-6 text-red-300 text-sm flex items-center gap-3">
        <svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
          <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
        </svg>
        {{ errorSaldos }}
      </div>

      <!-- ── TARJETAS DE SALDO ────────────────────────────────────────── -->
      <template v-else-if="saldos">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">

          <!-- Saldo Total -->
          <div class="relative bg-gradient-to-br from-emerald-500/20 to-teal-500/10 border border-emerald-500/25 rounded-2xl p-6 overflow-hidden group hover:border-emerald-400/40 transition-all duration-300">
            <div class="absolute -right-6 -bottom-6 w-32 h-32 rounded-full bg-emerald-500/8 group-hover:bg-emerald-500/14 transition-all duration-500"></div>
            <p class="text-[11px] uppercase tracking-widest font-bold text-emerald-400/70 mb-1">Saldo Total</p>
            <p class="text-3xl font-black text-white tabular-nums leading-none mb-1">{{ COP(saldos.saldo_total) }}</p>
            <p class="text-xs text-white/40">Bruto: {{ COP(saldos.bruto_total) }}</p>
            <div class="mt-4 flex items-center gap-1.5">
              <div class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></div>
              <span class="text-[11px] text-emerald-400/80 font-semibold">Neto después de comisión</span>
            </div>
          </div>

          <!-- Saldo Disponible -->
          <div class="relative bg-white/4 border border-white/10 rounded-2xl p-6 overflow-hidden group hover:bg-white/6 hover:border-white/18 transition-all duration-300">
            <div class="absolute -right-6 -bottom-6 w-28 h-28 rounded-full bg-blue-500/6 group-hover:bg-blue-500/10 transition-all duration-500"></div>
            <p class="text-[11px] uppercase tracking-widest font-bold text-blue-300/70 mb-1">Disponible para Retiro</p>
            <p class="text-3xl font-black text-blue-300 tabular-nums leading-none mb-1">{{ COP(saldos.saldo_disponible) }}</p>
            <p class="text-xs text-white/40">Ventas completadas y liquidadas</p>
            <button
              v-if="saldos.saldo_disponible > 0"
              @click="abrirRetiro"
              class="mt-4 text-[11px] font-black uppercase tracking-widest text-blue-300 hover:text-blue-200 transition-colors flex items-center gap-1"
            >
              Retirar ahora
              <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7"/></svg>
            </button>
          </div>

          <!-- Saldo Pendiente -->
          <div class="relative bg-white/4 border border-white/10 rounded-2xl p-6 overflow-hidden group hover:bg-white/6 hover:border-white/18 transition-all duration-300">
            <div class="absolute -right-6 -bottom-6 w-28 h-28 rounded-full bg-amber-500/6 group-hover:bg-amber-500/10 transition-all duration-500"></div>
            <p class="text-[11px] uppercase tracking-widest font-bold text-amber-400/70 mb-1">Saldo Pendiente</p>
            <p class="text-3xl font-black text-amber-400 tabular-nums leading-none mb-1">{{ COP(saldos.saldo_pendiente) }}</p>
            <p class="text-xs text-white/40">Transacciones en proceso</p>
            <div class="mt-4 flex items-center gap-1.5">
              <div class="w-1.5 h-1.5 rounded-full bg-amber-400/70 animate-pulse"></div>
              <span class="text-[11px] text-amber-400/70 font-semibold">Aguardando confirmación</span>
            </div>
          </div>

          <!-- Total Retirado -->
          <div class="relative bg-white/4 border border-white/10 rounded-2xl p-6 overflow-hidden group hover:bg-white/6 hover:border-white/18 transition-all duration-300 sm:col-span-3 lg:col-span-1">
            <div class="absolute -right-6 -bottom-6 w-28 h-28 rounded-full bg-red-500/6 group-hover:bg-red-500/10 transition-all duration-500"></div>
            <p class="text-[11px] uppercase tracking-widest font-bold text-red-400/70 mb-1">Dinero Retirado</p>
            <p class="text-3xl font-black text-red-400 tabular-nums leading-none mb-1">{{ COP(saldos.retiros_realizados ?? 0) }}</p>
            <p class="text-xs text-white/40">Total retirado de la plataforma</p>
            <div class="mt-4 flex items-center gap-1.5">
              <div class="w-1.5 h-1.5 rounded-full bg-red-400/70"></div>
              <span v-if="Number(saldos.saldo_comprometido || 0) > Number(saldos.retiros_realizados || 0)" class="text-[11px] text-amber-400/80 font-semibold">
                En proceso: {{ COP(Math.max(0, Number(saldos.saldo_comprometido || 0) - Number(saldos.retiros_realizados || 0))) }}
              </span>
              <span v-else class="text-[11px] text-red-400/70 font-semibold">Salida de capital</span>
            </div>
          </div>
        </div>
      </template>

      <!-- ── TABS SELECTOR ────────────────────────────────────────── -->
      <div class="flex items-center gap-1 bg-white/5 p-1 rounded-2xl border border-white/10 w-fit">
        <button
          @click="activeTab = 'movimientos'"
          :class="[
            'px-6 py-2.5 rounded-xl text-xs font-black uppercase tracking-widest transition-all',
            activeTab === 'movimientos' ? 'bg-emerald-500 text-black shadow-lg shadow-emerald-500/20' : 'text-white/40 hover:text-white/70'
          ]"
        >
          Movimientos
        </button>
        <button
          @click="activeTab = 'retiros'"
          :class="[
            'px-6 py-2.5 rounded-xl text-xs font-black uppercase tracking-widest transition-all',
            activeTab === 'retiros' ? 'bg-emerald-500 text-black shadow-lg shadow-emerald-500/20' : 'text-white/40 hover:text-white/70'
          ]"
        >
          Historial de Retiros
        </button>
      </div>

      <!-- ── TABLA DE MOVIMIENTOS ────────────────────────────────────── -->
      <div v-if="activeTab === 'movimientos'" class="bg-white/3 border border-white/8 rounded-2xl overflow-hidden animate-fade-in">

        <!-- Cabecera con filtros -->
        <div class="px-6 py-5 border-b border-white/8 flex flex-col sm:flex-row items-start sm:items-center gap-4 justify-between">
          <div>
            <h2 class="font-black text-white text-base">Historial de Movimientos</h2>
            <p class="text-xs text-white/35 mt-0.5">{{ paginacion.total_count }} transacciones encontradas</p>
          </div>

          <div class="flex flex-wrap items-center gap-3 w-full sm:w-auto">
            <!-- Filtro tipo -->
            <div class="flex items-center gap-1 bg-white/6 rounded-xl p-1 overflow-x-auto no-scrollbar max-w-full">
              <button
                v-for="t in ['todos','ingreso','pendiente','reembolso']" :key="t"
                @click="filtroTipo = t; aplicarFiltros()"
                :class="[
                  'px-3 py-1.5 rounded-lg text-[10px] sm:text-[11px] font-bold uppercase tracking-wider transition-all whitespace-nowrap',
                  filtroTipo === t ? 'bg-emerald-500 text-black' : 'text-white/40 hover:text-white/70'
                ]"
              >{{ filtroLabels[t] }}</button>
            </div>

            <!-- Filtro fecha desde/hasta -->
            <div class="flex items-center gap-2 w-full sm:w-auto">
              <input type="date" v-model="filtroDesde" @change="aplicarFiltros"
                class="flex-1 sm:flex-initial bg-white/6 border border-white/10 text-white/70 text-[10px] sm:text-xs rounded-xl px-3 py-2 focus:outline-none focus:border-emerald-400/50 transition-colors" />
              <input type="date" v-model="filtroHasta" @change="aplicarFiltros"
                class="flex-1 sm:flex-initial bg-white/6 border border-white/10 text-white/70 text-[10px] sm:text-xs rounded-xl px-3 py-2 focus:outline-none focus:border-emerald-400/50 transition-colors" />
            </div>

            <!-- Exportar Reporte -->
            <div ref="exportMenuRef" class="relative w-full sm:w-auto">
              <button
                type="button"
                @click="toggleMenuExport"
                :disabled="exportando"
                :aria-expanded="showExportDesktop || showExportMobile"
                aria-haspopup="menu"
                class="w-full sm:w-auto flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-white/8 border border-white/12 text-white/70 hover:bg-white/12 hover:text-white text-xs font-bold transition-all disabled:opacity-50 focus:outline-none focus:ring-2 focus:ring-emerald-400/50"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.5">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v1a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
                </svg>
                {{ exportando ? 'Exportando…' : 'Exportar como' }}
              </button>
              
              <!-- Dropdown Formatos (Desktop: click & teclado accesible) -->
              <div
                v-show="showExportDesktop"
                role="menu"
                class="hidden sm:block absolute right-0 top-full mt-2 w-48 bg-[#0d2114] border border-white/10 rounded-xl shadow-2xl z-20 overflow-hidden"
              >
                <button type="button" role="menuitem" @click="exportarReporte('csv')" class="w-full text-left px-4 py-3 text-xs hover:bg-white/5 focus:bg-white/10 focus:outline-none flex items-center gap-3 border-b border-white/5">
                  <span class="w-8 h-8 rounded bg-white/5 flex items-center justify-center text-[10px] font-black text-white/30">CSV</span>
                  <div>
                    <p class="text-white font-bold">CSV</p>
                    <p class="text-white/35 text-[9px]">Valores separados por coma</p>
                  </div>
                </button>
                <button type="button" role="menuitem" @click="exportarReporte('excel')" class="w-full text-left px-4 py-3 text-xs hover:bg-white/5 focus:bg-white/10 focus:outline-none flex items-center gap-3 border-b border-white/5">
                  <span class="w-8 h-8 rounded bg-emerald-500/10 flex items-center justify-center text-[10px] font-black text-emerald-400">XLS</span>
                  <div>
                    <p class="text-white font-bold font-white">Excel</p>
                    <p class="text-white/35 text-[9px]">Hoja de cálculo profesional</p>
                  </div>
                </button>
                <button type="button" role="menuitem" @click="exportarReporte('pdf')" class="w-full text-left px-4 py-3 text-xs hover:bg-white/5 focus:bg-white/10 focus:outline-none flex items-center gap-3">
                  <span class="w-8 h-8 rounded bg-red-500/10 flex items-center justify-center text-[10px] font-black text-red-400">PDF</span>
                  <div>
                    <p class="text-white font-bold">PDF</p>
                    <p class="text-white/35 text-[9px]">Documento financiero</p>
                  </div>
                </button>
              </div>
            </div>
          </div>
        </div>

        <div v-if="errorExport" class="mx-6 mt-4 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-3 text-xs text-red-300 flex items-center gap-2" role="alert">
          <svg class="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
          {{ errorExport }}
        </div>

        <!-- Loading skeleton movimientos -->
        <div v-if="cargandoMovs" class="p-6 space-y-3">
          <div v-for="i in 5" :key="i" class="h-14 bg-white/4 rounded-xl animate-pulse relative overflow-hidden">
            <div class="shimmer absolute inset-0 rounded-xl"></div>
          </div>
        </div>

        <div v-else-if="errorMovs" class="m-6 bg-red-500/10 border border-red-500/20 rounded-xl p-4 text-sm text-red-300 flex items-center gap-3" role="alert">
          <svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
          {{ errorMovs }}
        </div>

        <!-- Tabla / Vista Móvil -->
        <div v-else-if="movimientos.length > 0">
          
          <!-- Vista Móvil: Cards (Visible solo en sm:hidden) -->
          <div class="sm:hidden divide-y divide-white/5">
            <div 
              v-for="m in movimientos" :key="m.id"
              class="p-4 space-y-3 active:bg-white/5 transition-colors"
            >
              <div class="flex items-center justify-between">
                <span class="text-[10px] font-mono text-white/30 uppercase">{{ m.referencia }}</span>
                <span :class="['text-[9px] font-bold px-2 py-0.5 rounded-full border uppercase tracking-widest', tipoClases[m.tipo]]">
                  {{ tipoLabel[m.tipo] }}
                </span>
              </div>
              
              <div class="flex items-start gap-3">
                <div :class="['w-10 h-10 rounded-xl flex items-center justify-center border shrink-0', tipoClases[m.tipo]]">
                  <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" :d="tipoIcono[m.tipo]"/>
                  </svg>
                </div>
                <div class="flex-1 min-w-0">
                  <p class="text-xs font-bold text-white truncate">{{ m.concepto }}</p>
                  <p class="text-[10px] text-white/40 mt-0.5">{{ formatFecha(m.fecha) }}</p>
                </div>
                <div class="text-right">
                  <p :class="['text-sm font-black tabular-nums', m.tipo === 'ingreso' ? 'text-emerald-400' : m.tipo === 'reembolso' ? 'text-red-400' : 'text-amber-400']">
                    {{ COP(m.monto_neto) }}
                  </p>
                  <p class="text-[10px] text-white/20 line-through tabular-nums" v-if="m.monto_bruto !== m.monto_neto">
                    {{ COP(m.monto_bruto) }}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <!-- Vista Desktop: Tabla (Oculta en móviles) -->
          <div class="hidden sm:block overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="text-[10px] uppercase tracking-widest text-white/30 font-bold border-b border-white/6">
                  <th class="text-left px-6 py-3">Referencia</th>
                  <th class="text-left px-4 py-3">Fecha</th>
                  <th class="text-left px-4 py-3">Concepto</th>
                  <th class="text-center px-4 py-3">Tipo</th>
                  <th class="text-center px-4 py-3">Estado</th>
                  <th class="text-right px-4 py-3">Bruto</th>
                  <th class="text-right px-4 py-3">Comisión</th>
                  <th class="text-right px-6 py-3">Neto</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-white/5">
                <tr
                  v-for="m in movimientos"
                  :key="m.id"
                  class="hover:bg-white/3 transition-colors duration-150 group"
                >
                  <td class="px-6 py-3.5 font-mono text-xs text-white/50 group-hover:text-white/70 transition-colors">
                    {{ m.referencia }}
                  </td>
                  <td class="px-4 py-3.5 text-xs text-white/45 whitespace-nowrap">
                    {{ formatFecha(m.fecha) }}
                  </td>
                  <td class="px-4 py-3.5 text-xs text-white/70 max-w-[200px] truncate">{{ m.concepto }}</td>
                  <td class="px-4 py-3.5 text-center">
                    <span :class="['inline-flex items-center gap-1 text-[10px] font-bold px-2.5 py-1 rounded-full border', tipoClases[m.tipo] || 'text-white/40 bg-white/5 border-white/10']">
                      <svg class="w-3 h-3 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
                        <path stroke-linecap="round" stroke-linejoin="round" :d="tipoIcono[m.tipo] || 'M12 5v14'"/>
                      </svg>
                      {{ tipoLabel[m.tipo] || m.tipo }}
                    </span>
                  </td>
                  <td class="px-4 py-3.5 text-center">
                    <span class="text-[10px] font-semibold text-white/50 bg-white/5 border border-white/8 px-2.5 py-1 rounded-full">{{ m.estado }}</span>
                  </td>
                  <td class="px-4 py-3.5 text-right font-mono text-xs text-white/60 tabular-nums">
                    {{ COP(m.monto_bruto) }}
                  </td>
                  <td class="px-4 py-3.5 text-right font-mono text-xs text-red-400/70 tabular-nums">
                    -{{ COP(m.comision) }}
                  </td>
                  <td class="px-6 py-3.5 text-right font-mono font-black tabular-nums"
                    :class="m.tipo === 'ingreso' ? 'text-emerald-400' : m.tipo === 'reembolso' ? 'text-red-400' : 'text-amber-400'">
                    {{ COP(m.monto_neto) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Empty state -->
        <div v-else class="py-20 text-center">
          <div class="w-16 h-16 mx-auto rounded-2xl bg-white/5 border border-white/8 flex items-center justify-center mb-4">
            <svg class="w-8 h-8 text-white/20" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.5">
              <path stroke-linecap="round" stroke-linejoin="round" d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 0 0 3-3V8a3 3 0 0 0-3-3H6a3 3 0 0 0-3 3v8a3 3 0 0 0 3 3z"/>
            </svg>
          </div>
          <p class="text-white/30 font-semibold">Sin movimientos para los filtros seleccionados</p>
        </div>

        <!-- Paginación -->
        <div v-if="paginacion.total_pages > 1" class="px-6 py-4 border-t border-white/6 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p class="text-xs text-white/30 text-center sm:text-left">
            Página {{ paginacion.page }} de {{ paginacion.total_pages }}
            · {{ paginacion.total_count }} registros
          </p>
          <div class="flex items-center gap-1">
            <button
              @click="irPagina(paginacion.page - 1)"
              :disabled="paginacion.page === 1"
              class="w-8 h-8 rounded-lg bg-white/6 border border-white/10 text-white/50 hover:bg-white/10 hover:text-white transition-all disabled:opacity-30 flex items-center justify-center"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M15 19l-7-7 7-7"/></svg>
            </button>
            <button
              v-for="p in paginasVisibles" :key="p"
              @click="irPagina(p)"
              :class="[
                'w-8 h-8 rounded-lg text-xs font-bold transition-all',
                paginacion.page === p ? 'bg-emerald-500 text-black' : 'bg-white/6 border border-white/10 text-white/50 hover:bg-white/10 hover:text-white'
              ]"
            >{{ p }}</button>
            <button
              @click="irPagina(paginacion.page + 1)"
              :disabled="paginacion.page === paginacion.total_pages"
              class="w-8 h-8 rounded-lg bg-white/6 border border-white/10 text-white/50 hover:bg-white/10 hover:text-white transition-all disabled:opacity-30 flex items-center justify-center"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M9 5l7 7-7 7"/></svg>
            </button>
          </div>
        </div>

      </div>

      <!-- ── TABLA DE RETIROS ────────────────────────────────────── -->
      <div v-if="activeTab === 'retiros'" class="bg-white/3 border border-white/8 rounded-2xl overflow-hidden animate-fade-in">
        <div class="px-6 py-5 border-b border-white/8">
          <h2 class="font-black text-white text-base">Historial de Retiros</h2>
          <p class="text-xs text-white/35 mt-0.5">Dinero transferido a tus cuentas personales</p>
        </div>

        <div v-if="cargandoRetiros" class="p-6 space-y-3">
          <div v-for="i in 3" :key="i" class="h-16 bg-white/4 rounded-xl animate-pulse relative overflow-hidden">
            <div class="shimmer absolute inset-0 rounded-xl"></div>
          </div>
        </div>

        <div v-else-if="errorRetiros" class="m-6 bg-red-500/10 border border-red-500/20 rounded-xl p-4 text-sm text-red-300 flex items-center gap-3" role="alert">
          <svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
          {{ errorRetiros }}
        </div>

        <div v-else-if="retiros.length > 0">
          
          <!-- Vista Móvil: Cards -->
          <div class="sm:hidden divide-y divide-white/5">
            <div 
              v-for="r in retiros" :key="r.id"
              class="p-4 space-y-3 active:bg-white/5 transition-colors"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="text-[10px] font-mono text-white/30 uppercase truncate">{{ r.referencia }}</span>
                <span :class="['text-[9px] font-bold px-2 py-0.5 rounded-full border uppercase tracking-widest shrink-0', estadoRetiroClase(r.estado)]">
                  {{ r.estado || 'Pendiente' }}
                </span>
              </div>
              
              <div class="flex items-start gap-3">
                <div class="w-10 h-10 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center shrink-0">
                  <svg class="w-5 h-5 text-white/30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" :d="metodoIconos[r.metodo] || metodoIconos.transferencia_bancaria"/>
                  </svg>
                </div>
                <div class="flex-1 min-w-0">
                  <p class="text-xs font-bold text-white truncate">{{ r.metodo.replace('_', ' ').toUpperCase() }}</p>
                  <p class="text-[10px] text-white/40 mt-0.5">{{ formatFecha(r.fecha) }}</p>
                </div>
                <div class="text-right">
                  <p class="text-sm font-black tabular-nums text-red-400">
                    -{{ COP(r.monto) }}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <!-- Vista Desktop: Tabla -->
          <div class="hidden sm:block overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="text-[10px] uppercase tracking-widest text-white/30 font-bold border-b border-white/6">
                  <th class="text-left px-6 py-3">Referencia</th>
                  <th class="text-left px-4 py-3">Fecha Solicitud</th>
                  <th class="text-left px-4 py-3">Método</th>
                  <th class="text-center px-4 py-3">Estado</th>
                  <th class="text-right px-6 py-3">Monto</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-white/5">
                <tr v-for="r in retiros" :key="r.id" class="hover:bg-white/3 transition-colors duration-150">
                  <td class="px-6 py-4 font-mono text-xs text-white/50">{{ r.referencia }}</td>
                  <td class="px-4 py-4 text-xs text-white/45">{{ formatFecha(r.fecha) }}</td>
                  <td class="px-4 py-4">
                    <div class="flex items-center gap-2">
                      <div class="w-7 h-7 rounded bg-white/5 border border-white/10 flex items-center justify-center">
                        <svg class="w-4 h-4 text-white/40" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path stroke-linecap="round" stroke-linejoin="round" :d="metodoIconos[r.metodo] || metodoIconos.transferencia_bancaria"/>
                        </svg>
                      </div>
                      <span class="text-xs text-white/70">{{ r.metodo.replace('_', ' ').toUpperCase() }}</span>
                    </div>
                  </td>
                  <td class="px-4 py-4 text-center">
                    <span :class="['text-[10px] font-bold px-2.5 py-1 rounded-full border', estadoRetiroClase(r.estado)]">
                      {{ r.estado || 'Pendiente' }}
                    </span>
                  </td>
                  <td class="px-6 py-4 text-right font-black text-red-400 tabular-nums">
                    -{{ COP(r.monto) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <div v-else class="py-20 text-center">
          <div class="w-16 h-16 mx-auto rounded-2xl bg-white/5 border border-white/8 flex items-center justify-center mb-4">
            <svg class="w-8 h-8 text-white/20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
            </svg>
          </div>
          <p class="text-white/30 font-semibold">Aún no has realizado ningún retiro</p>
        </div>
      </div>
    </main>

    <!-- ══ MODAL DE RETIRO ════════════════════════════════════════════════ -->
    <Transition
      enter-active-class="transition ease-out duration-200"
      enter-from-class="opacity-0"
      enter-to-class="opacity-100"
      leave-active-class="transition ease-in duration-150"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div v-if="showRetiroModal" class="fixed inset-0 z-[100] flex items-center justify-center p-4">
        <div class="absolute inset-0 bg-black/75 backdrop-blur-md" @click="cerrarRetiro"></div>

        <Transition
          enter-active-class="transition ease-out duration-200"
          enter-from-class="opacity-0 scale-95 translate-y-4"
          enter-to-class="opacity-100 scale-100 translate-y-0"
        >
          <div v-if="showRetiroModal" class="relative bg-[#0d1f14] border border-white/10 rounded-3xl shadow-2xl w-full max-w-lg overflow-hidden">

            <!-- Decoración superior -->
            <div class="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-emerald-500 via-teal-400 to-emerald-600"></div>

            <!-- Header -->
            <div class="px-7 pt-7 pb-5 border-b border-white/8 flex items-center justify-between">
              <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-500/25 flex items-center justify-center">
                  <svg class="w-5 h-5 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M3 10h18M7 15h1m4 0h1m-7 4h12a3 3 0 0 0 3-3V8a3 3 0 0 0-3-3H6a3 3 0 0 0-3 3v8a3 3 0 0 0 3 3z"/>
                  </svg>
                </div>
                <div>
                  <h3 class="text-lg font-black text-white">Solicitar Retiro</h3>
                  <p class="text-sm text-white/40">Disponible: <span class="text-emerald-400 font-bold">{{ COP(saldos?.saldo_disponible) }}</span></p>
                </div>
              </div>
              <button @click="cerrarRetiro" class="text-white/30 hover:text-white transition-colors">
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12"/></svg>
              </button>
            </div>

            <!-- Estado de éxito -->
            <div v-if="retiroExito" class="px-7 py-10 text-center">
              <div class="w-16 h-16 mx-auto rounded-2xl bg-emerald-500/15 border border-emerald-500/25 flex items-center justify-center mb-5">
                <svg class="w-8 h-8 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7"/>
                </svg>
              </div>
              <h4 class="text-xl font-black text-white mb-2">¡Retiro Solicitado!</h4>
              <p class="text-white/50 text-sm mb-4">{{ retiroExito.mensaje }}</p>
              <div class="bg-white/5 border border-white/8 rounded-2xl p-4 text-left space-y-2">
                <div class="flex justify-between text-sm">
                  <span class="text-white/40">Referencia</span>
                  <span class="font-mono text-white/70 text-xs">{{ retiroExito.referencia }}</span>
                </div>
                <div class="flex justify-between text-sm">
                  <span class="text-white/40">Monto</span>
                  <span class="font-black text-emerald-400">{{ COP(retiroExito.monto) }}</span>
                </div>
                <div class="flex justify-between text-sm">
                  <span class="text-white/40">Tiempo estimado</span>
                  <span class="text-white/70 text-xs">{{ retiroExito.estimado || '3-5 días hábiles' }}</span>
                </div>
              </div>
            </div>

            <!-- Formulario -->
            <div v-else class="px-7 py-6 space-y-5 max-h-[70vh] overflow-y-auto">

              <!-- Monto -->
              <div>
                <label class="text-[10px] uppercase tracking-widest font-bold text-white/40 block mb-2">Monto a Retirar (COP)</label>
                <div class="relative">
                  <span class="absolute left-4 top-1/2 -translate-y-1/2 text-white/30 font-bold text-sm">$</span>
                  <input
                    v-model="retiroMonto"
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    min="0.01"
                    :max="saldos?.saldo_disponible"
                    class="w-full bg-white/5 border border-white/10 rounded-xl pl-8 pr-4 py-3.5 text-white text-lg font-black tabular-nums focus:outline-none focus:border-emerald-400/50 transition-colors placeholder:text-white/15"
                  />
                </div>
                <p class="text-[10px] text-white/30 mt-1.5">Disponible: {{ COP(saldos?.saldo_disponible) }} · Hasta 2 decimales</p>
              </div>

              <!-- Método de retiro -->
              <div>
                <label class="text-[10px] uppercase tracking-widest font-bold text-white/40 block mb-3">Método de Retiro</label>
                <div class="grid grid-cols-2 gap-2.5">
                  <button
                    type="button"
                    v-for="m in saldos?.metodos_retiro" :key="m.id"
                    @click="seleccionarMetodo(m.id)"
                    :class="[
                      'flex flex-col items-start gap-1 p-4 rounded-xl border transition-all text-left',
                      retiroMetodo === m.id
                        ? 'bg-emerald-500/15 border-emerald-400/50 shadow-lg shadow-emerald-500/10'
                        : 'bg-white/4 border-white/10 hover:border-white/20 hover:bg-white/6'
                    ]"
                  >
                    <div class="flex items-center gap-2">
                      <svg class="w-4 h-4 flex-shrink-0" :class="retiroMetodo === m.id ? 'text-emerald-400' : 'text-white/35'"
                        fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.5">
                        <path stroke-linecap="round" stroke-linejoin="round" :d="metodoIconos[m.id] || metodoIconos.transferencia_bancaria"/>
                      </svg>
                      <span :class="['text-sm font-black', retiroMetodo === m.id ? 'text-emerald-300' : 'text-white/70']">{{ m.nombre }}</span>
                    </div>
                    <span class="text-[10px] text-white/35 pl-6">{{ m.descripcion }}</span>
                  </button>
                </div>
              </div>

              <!-- Datos adicionales: transferencia bancaria -->
              <div v-if="retiroMetodo === 'transferencia_bancaria'" class="space-y-3">
                <label class="text-[10px] uppercase tracking-widest font-bold text-white/40 block">Datos Bancarios</label>
                <input v-model="retiroDatos.banco" placeholder="Nombre del Banco" class="input-liq" />
                <div class="grid grid-cols-2 gap-3">
                  <input v-model="retiroDatos.cuenta" placeholder="Número de cuenta" class="input-liq" />
                  <select v-model="retiroDatos.tipo_cuenta" class="input-liq">
                    <option value="ahorros">Ahorros</option>
                    <option value="corriente">Corriente</option>
                  </select>
                </div>
                <input v-model="retiroDatos.titular" placeholder="Nombre del titular" class="input-liq" />
                <input v-model="retiroDatos.numero" placeholder="Número de documento (CC / NIT)" class="input-liq" />
              </div>

              <!-- Datos: Nequi / Daviplata -->
              <div v-if="retiroMetodo === 'nequi' || retiroMetodo === 'daviplata'" class="space-y-3">
                <label class="text-[10px] uppercase tracking-widest font-bold text-white/40 block">Datos de {{ retiroMetodo === 'nequi' ? 'Nequi' : 'Daviplata' }}</label>
                <input v-model="retiroDatos.cuenta" maxlength="10" inputmode="numeric" placeholder="Celular de 10 dígitos (ej. 3001234567)" class="input-liq" />
                <input v-model="retiroDatos.titular" placeholder="Nombre completo del titular" class="input-liq" />
                <input v-model="retiroDatos.numero" placeholder="Número de documento (CC / NIT)" class="input-liq" />
              </div>

              <!-- Error -->
              <div v-if="retiroError" class="flex items-center gap-2.5 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-3 text-sm text-red-300">
                <svg class="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                </svg>
                {{ retiroError }}
              </div>
            </div>

            <!-- Footer del modal -->
            <div v-if="!retiroExito" class="px-7 pb-7 flex gap-3">
              <button @click="cerrarRetiro"
                class="flex-1 px-6 py-3.5 rounded-xl border border-white/10 text-white/50 font-bold hover:bg-white/5 hover:text-white transition-all text-sm">
                Cancelar
              </button>
              <button @click="confirmarRetiro" :disabled="retiroProcesando"
                class="flex-1 px-6 py-3.5 rounded-xl font-black text-sm transition-all flex items-center justify-center gap-2 bg-emerald-500 hover:bg-emerald-400 text-black disabled:opacity-50 disabled:cursor-not-allowed shadow-lg shadow-emerald-500/20">
                <svg v-if="retiroProcesando" class="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
                </svg>
                {{ retiroProcesando ? 'Procesando…' : 'Confirmar Retiro' }}
              </button>
            </div>

          </div>
        </Transition>
      </div>
    </Transition>
    
    <!-- ══ SELECTOR DE EXPORTACIÓN MÓVIL (BOTTOM SHEET) ════════════════ -->
    <Transition
      enter-active-class="transition ease-out duration-300"
      enter-from-class="opacity-0"
      enter-to-class="opacity-100"
      leave-active-class="transition ease-in duration-200"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div v-if="showExportMobile" class="fixed inset-0 z-[110] flex items-end justify-center sm:hidden">
        <div class="absolute inset-0 bg-black/60 backdrop-blur-sm" @click="showExportMobile = false"></div>

        <Transition
          enter-active-class="transition ease-out duration-300 transform"
          enter-from-class="translate-y-full"
          enter-to-class="translate-y-0"
          leave-active-class="transition ease-in duration-200 transform"
          leave-from-class="translate-y-0"
          leave-to-class="translate-y-full"
        >
          <div v-if="showExportMobile" class="relative bg-[#0d1f14] border-t border-white/10 rounded-t-[2.5rem] shadow-2xl w-full p-8 pb-12 overflow-hidden">
            <div class="absolute top-0 left-1/2 -translate-x-1/2 mt-3 w-12 h-1.5 bg-white/10 rounded-full"></div>
            
            <div class="mb-8">
              <h3 class="text-xl font-black text-white">Exportar Reporte</h3>
              <p class="text-sm text-white/40">Selecciona el formato para descargar tu historial</p>
            </div>

            <div class="grid grid-cols-1 gap-3">
              <button @click="exportarReporte('csv'); showExportMobile = false" class="flex items-center gap-4 p-5 rounded-2xl bg-white/5 border border-white/8 active:bg-white/10 transition-all text-left">
                <div class="w-12 h-12 rounded-xl bg-white/5 flex items-center justify-center text-xs font-black text-white/40 border border-white/5">CSV</div>
                <div>
                  <p class="font-bold text-white">Archivo CSV</p>
                  <p class="text-[11px] text-white/30">Valores estándar separados por coma</p>
                </div>
              </button>
              
              <button @click="exportarReporte('excel'); showExportMobile = false" class="flex items-center gap-4 p-5 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 active:bg-emerald-500/20 transition-all text-left">
                <div class="w-12 h-12 rounded-xl bg-emerald-500/20 flex items-center justify-center text-xs font-black text-emerald-400 border border-emerald-500/20">XLS</div>
                <div>
                  <p class="font-bold text-white">Hoja de Cálculo Excel</p>
                  <p class="text-[11px] text-emerald-400/50">Formato profesional para análisis de datos</p>
                </div>
              </button>

              <button @click="exportarReporte('pdf'); showExportMobile = false" class="flex items-center gap-4 p-5 rounded-2xl bg-red-500/10 border border-red-500/20 active:bg-red-500/20 transition-all text-left">
                <div class="w-12 h-12 rounded-xl bg-red-500/20 flex items-center justify-center text-xs font-black text-red-400 border border-red-500/20">PDF</div>
                <div>
                  <p class="font-bold text-white">Documento PDF</p>
                  <p class="text-[11px] text-red-400/50">Reporte financiero listo para imprimir</p>
                </div>
              </button>
            </div>

            <button @click="showExportMobile = false" class="mt-6 w-full py-4 text-sm font-bold text-white/40 hover:text-white transition-colors">
              Cancelar
            </button>
          </div>
        </Transition>
      </div>
    </Transition>

  </div>
</template>

<style scoped>
.input-liq {
  width: 100%;
  background-color: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 0.75rem;
  padding: 0.75rem 1rem;
  color: white;
  font-size: 0.875rem;
  transition-property: all;
  transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
  transition-duration: 150ms;
}
.input-liq:focus {
  outline: 2px solid transparent;
  outline-offset: 2px;
  border-color: rgba(52, 211, 153, 0.5); /* emerald-400/50 */
}
.input-liq::placeholder {
  color: rgba(255, 255, 255, 0.2);
}

/* Shimmer loader */
.shimmer {
  background: linear-gradient(
    90deg,
    rgba(255,255,255,0) 0%,
    rgba(255,255,255,0.04) 50%,
    rgba(255,255,255,0) 100%
  );
  background-size: 200% 100%;
  animation: shimmer 1.6s infinite;
}
@keyframes shimmer {
  0%   { background-position: -200% 0; }
  100% { background-position:  200% 0; }
}

/* Scrollbar */
::-webkit-scrollbar       { width: 4px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,.1); border-radius: 4px; }
</style>
