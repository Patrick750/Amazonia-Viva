<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue';
import axios from '@/api/axios';
import { useRouter, useRoute } from 'vue-router';
import { useCarrito } from '@/composables/useCarrito';
import { useCatalogo } from '@/composables/useCatalogo';
import { formatearFechaHoraColombia } from '@/utils/fechaColombia';

const router = useRouter();
const route = useRoute();
const {
  totalFinal,
  subtotalProductos,
  subtotalTours,
  tarifaEcologica,
  toursSeleccionados,
  productosSeleccionados,
  itemsSeleccionados,
  itemsCarrito,
  cargarDesdeBackend,
} = useCarrito();

const { actualizarStockLocal } = useCatalogo();

const modalEstadoAbierto = ref(false);
const mostrarModalTerminos = ref(false);
const omitirModalTerminos = ref(false);
const haOmitidoTerminos = ref(localStorage.getItem('omitirTerminosModal') === 'true');
const rolUsuario = localStorage.getItem('rol') || '';

const safeJsonParse = (raw, fallback) => {
  if (!raw) return fallback;
  try {
    const parsed = JSON.parse(raw);
    return parsed ?? fallback;
  } catch {
    return fallback;
  }
};

const esUrlWompiSegura = (url) =>
  typeof url === 'string' && /^https:\/\/checkout\.wompi\.co\//i.test(url.trim());

const extraerMensajeError = (error, fallback = 'No se pudo completar la operación. Puedes reintentar.') => {
  const data = error?.response?.data;
  if (!data) return fallback;
  if (typeof data === 'string' && data.trim()) return data.trim();
  if (typeof data.error === 'string' && data.error.trim()) return data.error.trim();
  if (typeof data.detail === 'string' && data.detail.trim()) return data.detail.trim();
  if (typeof data.mensaje === 'string' && data.mensaje.trim()) return data.mensaje.trim();
  if (typeof data === 'object') {
    const mensajes = [];
    const recolectar = (obj, prefijo = '') => {
      if (Array.isArray(obj)) {
        obj.forEach(item => recolectar(item, prefijo));
      } else if (obj && typeof obj === 'object') {
        for (const [k, v] of Object.entries(obj)) {
          if (k === 'venta_id') continue;
          const ruta = prefijo ? `${prefijo}.${k}` : k;
          recolectar(v, ruta);
        }
      } else if (typeof obj === 'string' && obj.trim()) {
        mensajes.push(prefijo ? `${prefijo}: ${obj.trim()}` : obj.trim());
      }
    };
    recolectar(data);
    if (mensajes.length > 0) return mensajes.join(' · ');
  }
  return fallback;
};

// Determinar si hay productos físicos en el carrito para mostrar el formulario de envío
const requiereEnvio = computed(() =>
  Boolean(productosSeleccionados?.value?.length > 0)
);

// Helper para formato de moneda
const formatPrecio = (valor) =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 0 }).format(valor || 0);

// --- ESTADOS DE FORMULARIO (Con persistencia) ---
const formTocado = ref(false);

const rawEnvio = safeJsonParse(sessionStorage.getItem('checkout_envio'), {});
const envioObj = rawEnvio && typeof rawEnvio === 'object' && !Array.isArray(rawEnvio) ? rawEnvio : {};
const envio = ref({
  nombre: String(envioObj.nombre ?? ''),
  telefono: String(envioObj.telefono ?? ''),
  direccion: String(envioObj.direccion ?? ''),
  apto: String(envioObj.apto ?? ''),
  ciudad: String(envioObj.ciudad ?? ''),
});

// La pasarela pendiente de integración no recopila datos de tarjetas.
sessionStorage.removeItem('checkout_forms_pago');
watch(envio, value => sessionStorage.setItem('checkout_envio', JSON.stringify(value)), { deep: true });

const envioNormalizado = computed(() => {
  if (!requiereEnvio.value) return null;
  return {
    nombre: envio.value.nombre.trim(),
    telefono: envio.value.telefono.trim(),
    direccion: envio.value.direccion.trim(),
    apto: envio.value.apto.trim(),
    ciudad: envio.value.ciudad.trim(),
  };
});

const obtenerViajerosGuardados = () => {
  const parsed = safeJsonParse(sessionStorage.getItem('checkout_viajeros'), []);
  return Array.isArray(parsed) ? parsed : [];
};

const resultadoPedido = ref(null);
const errorPago = ref('');
const modalError = ref('');
const cargandoPago = ref(false);
const consultandoPedido = ref(false);
const cancelandoPedido = ref(false);
const redirigiendoWompi = ref(false);
const tiposUltimaCompra = ref([]);

const MENSAJES_ESTADO = {
  Pagado: 'Pago confirmado por Wompi.',
  Simulado: 'Pago de prueba registrado, sin cobro real.',
  Pendiente: 'Aún esperamos la confirmación del pago por parte de Wompi.',
  Fallido: 'Pago fallido o pedido vencido. El inventario fue liberado y tu carrito se conservó.',
  Revision: 'El pago requiere revisión. Contacta al equipo con el número del pedido.',
  Reembolsado: 'Pago anulado o reembolsado.',
};

const estadoModalConfig = computed(() => {
  const estado = resultadoPedido.value?.estado_pago;
  switch (estado) {
    case 'Pagado':
      return {
        tema: 'emerald',
        badge: 'Pago confirmado',
        titulo: '¡Pago confirmado!',
        iconoBg: 'bg-emerald-500/20',
        iconoText: 'text-emerald-400',
        badgeClass: 'bg-emerald-500/15 border-emerald-400/30 text-emerald-300',
      };
    case 'Simulado':
      return {
        tema: 'teal',
        badge: 'Modo prueba · Sin cobro real',
        titulo: 'Pedido simulado registrado',
        iconoBg: 'bg-teal-500/20',
        iconoText: 'text-teal-300',
        badgeClass: 'bg-teal-500/15 border-teal-400/30 text-teal-200',
      };
    case 'Pendiente':
      return {
        tema: 'amber',
        badge: 'Pendiente de confirmación',
        titulo: 'Pago pendiente de confirmación',
        iconoBg: 'bg-amber-500/20',
        iconoText: 'text-amber-300',
        badgeClass: 'bg-amber-500/15 border-amber-400/30 text-amber-200',
      };
    case 'Fallido':
      return {
        tema: 'red',
        badge: 'No completado',
        titulo: 'Pago no completado',
        iconoBg: 'bg-red-500/20',
        iconoText: 'text-red-400',
        badgeClass: 'bg-red-500/15 border-red-400/30 text-red-300',
      };
    case 'Revision':
      return {
        tema: 'amber',
        badge: 'En revisión',
        titulo: 'Pago en revisión',
        iconoBg: 'bg-amber-500/20',
        iconoText: 'text-amber-300',
        badgeClass: 'bg-amber-500/15 border-amber-400/30 text-amber-200',
      };
    case 'Reembolsado':
      return {
        tema: 'slate',
        badge: 'Anulado / Reembolsado',
        titulo: 'Pago anulado o reembolsado',
        iconoBg: 'bg-slate-500/20',
        iconoText: 'text-slate-300',
        badgeClass: 'bg-slate-500/15 border-slate-400/30 text-slate-300',
      };
    default:
      return {
        tema: 'slate',
        badge: 'Estado del pedido',
        titulo: 'Estado del pedido',
        iconoBg: 'bg-white/10',
        iconoText: 'text-white/70',
        badgeClass: 'bg-white/10 border-white/20 text-white/70',
      };
  }
});

const mostrarBotonReservas = computed(() => {
  if (tiposUltimaCompra.value.length > 0) {
    return tiposUltimaCompra.value.includes('paquete');
  }
  return rolUsuario === 'turista';
});

const mostrarBotonProductos = computed(() => {
  if (tiposUltimaCompra.value.length > 0) {
    return tiposUltimaCompra.value.includes('producto');
  }
  return rolUsuario === 'turista' || rolUsuario === 'agencia';
});

const MAX_POLLING_INTENTOS = 12;
const POLLING_INTERVALO_MS = 3000;
let pollingTimer = null;
let pollingIntentos = 0;
let pollingErroresConsecutivos = 0;
const pollingActivo = ref(false);

const detenerPolling = () => {
  if (pollingTimer) {
    clearTimeout(pollingTimer);
    pollingTimer = null;
  }
  pollingActivo.value = false;
};

onBeforeUnmount(detenerPolling);

const limpiarOperacionPendiente = () => {
  sessionStorage.removeItem('checkout_operacion');
  sessionStorage.removeItem('checkout_pending_venta');
};

const limpiarCompraConfirmada = async (itemsComprados = null) => {
  const pendingGuardado = safeJsonParse(sessionStorage.getItem('checkout_pending_venta'), null);
  const lista = Array.isArray(itemsComprados) && itemsComprados.length > 0
    ? itemsComprados
    : (Array.isArray(pendingGuardado?.items) ? pendingGuardado.items : []);

  if (lista.length > 0) {
    actualizarStockLocal(lista);
    const clavesCompradas = new Set(lista.map(i => `${i.tipo}:${i.id}`));
    itemsCarrito.value = itemsCarrito.value.filter(
      i => !clavesCompradas.has(`${i.tipo}:${i.id}`)
    );
  }

  limpiarOperacionPendiente();
  sessionStorage.removeItem('checkout_viajeros');
  sessionStorage.removeItem('checkout_envio');
  sessionStorage.removeItem('checkout_metodo');
  sessionStorage.removeItem('checkout_forms_pago');
  await cargarDesdeBackend();
};

const consultarPedido = async ({
  ventaIdOverride = null,
  iniciarPolling = false,
  esPollingAutomatico = false,
} = {}) => {
  if (consultandoPedido.value) return;
  const pendingGuardado = safeJsonParse(sessionStorage.getItem('checkout_pending_venta'), null);
  const ventaIdRaw = ventaIdOverride
    || route.query.venta_id
    || resultadoPedido.value?.venta_id
    || pendingGuardado?.venta_id;
  const ventaId = Array.isArray(ventaIdRaw) ? ventaIdRaw[0] : ventaIdRaw;
  if (!ventaId) return;

  if (!esPollingAutomatico) {
    detenerPolling();
    pollingIntentos = 0;
    pollingErroresConsecutivos = 0;
    modalError.value = '';
  }

  consultandoPedido.value = true;
  try {
    const { data } = await axios.get(`api/venta/${encodeURIComponent(ventaId)}/estado/`);
    const estado = data?.estado_pago;
    resultadoPedido.value = {
      ...data,
      mensaje: MENSAJES_ESTADO[estado] || data?.mensaje || '',
    };
    modalEstadoAbierto.value = true;

    if (estado === 'Pagado' || estado === 'Simulado') {
      detenerPolling();
      await limpiarCompraConfirmada();
    } else if (estado === 'Fallido') {
      detenerPolling();
      limpiarOperacionPendiente();
    } else if (estado === 'Revision' || estado === 'Reembolsado') {
      detenerPolling();
      limpiarOperacionPendiente();
      await cargarDesdeBackend();
    } else if (estado === 'Pendiente') {
      pollingErroresConsecutivos = 0;
      if ((iniciarPolling || esPollingAutomatico) && pollingIntentos < MAX_POLLING_INTENTOS) {
        pollingIntentos += 1;
        pollingActivo.value = true;
        pollingTimer = setTimeout(() => {
          consultarPedido({ ventaIdOverride: ventaId, esPollingAutomatico: true });
        }, POLLING_INTERVALO_MS);
      } else {
        detenerPolling();
      }
    } else {
      detenerPolling();
    }
  } catch (error) {
    const msg = extraerMensajeError(
      error,
      'No se pudo consultar el pedido. Inicia sesión con la cuenta que lo creó.'
    );
    if (esPollingAutomatico) {
      pollingErroresConsecutivos += 1;
      modalError.value = msg;
      if (pollingIntentos < MAX_POLLING_INTENTOS && pollingErroresConsecutivos < 3) {
        pollingIntentos += 1;
        pollingTimer = setTimeout(() => {
          consultarPedido({ ventaIdOverride: ventaId, esPollingAutomatico: true });
        }, POLLING_INTERVALO_MS);
      } else {
        detenerPolling();
      }
    } else if (modalEstadoAbierto.value) {
      modalError.value = msg;
    } else {
      errorPago.value = msg;
    }
  } finally {
    consultandoPedido.value = false;
  }
};

const cancelarPedidoPendiente = async () => {
  if (cancelandoPedido.value || !resultadoPedido.value?.venta_id) return;
  detenerPolling();
  cancelandoPedido.value = true;
  modalError.value = '';
  try {
    await axios.post(`api/venta/${encodeURIComponent(resultadoPedido.value.venta_id)}/cancelar/`);
    limpiarOperacionPendiente();
    resultadoPedido.value = {
      ...resultadoPedido.value,
      estado: 'Cancelado',
      estado_pago: 'Fallido',
      checkout_url: null,
      mensaje: 'Pedido cancelado; inventario y cupos liberados. Tu carrito sigue intacto.',
    };
  } catch (error) {
    modalError.value = extraerMensajeError(
      error,
      'No se pudo cancelar el pedido. Consulta el estado del pago.'
    );
  } finally {
    cancelandoPedido.value = false;
  }
};

const reintentarPago = async () => {
  detenerPolling();
  limpiarOperacionPendiente();
  modalError.value = '';
  errorPago.value = '';
  modalEstadoAbierto.value = false;
  resultadoPedido.value = null;
  if (route.query.venta_id || route.query.id) {
    await router.replace('/pago');
  }
};

const irAWompi = () => {
  const url = resultadoPedido.value?.checkout_url;
  if (redirigiendoWompi.value || !esUrlWompiSegura(url)) return;
  redirigiendoWompi.value = true;
  window.location.assign(url);
};

onMounted(async () => {
  const pendingGuardado = safeJsonParse(sessionStorage.getItem('checkout_pending_venta'), null);
  if (Array.isArray(pendingGuardado?.tipos)) {
    tiposUltimaCompra.value = pendingGuardado.tipos;
  }

  const queryVentaId = Array.isArray(route.query.venta_id) ? route.query.venta_id[0] : route.query.venta_id;
  if (queryVentaId) {
    await consultarPedido({
      ventaIdOverride: queryVentaId,
      iniciarPolling: true,
    });
    return;
  }

  try {
    const { data } = await axios.get('api/venta/pendiente/');
    if (data?.venta_id && data?.estado_pago === 'Pendiente') {
      resultadoPedido.value = {
        ...data,
        mensaje: MENSAJES_ESTADO.Pendiente,
      };
      modalEstadoAbierto.value = true;
    }
  } catch {
    // Endpoint opcional: continuar normalmente si no existe o no hay pedido pendiente activo.
  }
});

const huellaPedido = computed(() => JSON.stringify({
  items: itemsSeleccionados.value.map(i => ({
    id: i.id,
    tipo: i.tipo,
    cantidad: i.cantidad,
    fecha_reserva: i.fecha_reserva ?? null,
  })),
  novedades: obtenerViajerosGuardados(),
  ...(requiereEnvio.value ? { envio: envioNormalizado.value } : {}),
}));

const obtenerClaveOperacion = () => {
  const guardada = safeJsonParse(sessionStorage.getItem('checkout_operacion'), null);
  if (guardada?.huella === huellaPedido.value && typeof guardada?.clave === 'string' && guardada.clave) {
    return guardada.clave;
  }
  const clave = crypto.randomUUID();
  sessionStorage.setItem('checkout_operacion', JSON.stringify({ huella: huellaPedido.value, clave }));
  return clave;
};

// --- LÓGICA DE VALIDACIÓN ---
const esEnvioValido = computed(() => {
  if (!requiereEnvio.value) return true;

  return envio.value.nombre.trim().length >= 3 &&
    envio.value.telefono.trim().length >= 7 &&
    envio.value.direccion.trim().length >= 5 &&
    envio.value.ciudad.trim().length >= 2;
});

const todoValido = computed(() => {
  if (!esEnvioValido.value || itemsSeleccionados.value.length === 0) return false;

  const toursSinFecha = toursSeleccionados.value.filter(t => !t.fecha_reserva);
  return toursSinFecha.length === 0;
});

// --- CLASES DINÁMICAS (Validación Visual) ---
const getClassInput = (esValido) => {
  if (!formTocado.value) {
    return 'border-white/15 bg-white/8 text-white focus:border-emerald-500/60 focus:bg-white/10';
  }
  if (!esValido) {
    return 'border-red-400 bg-red-900/20 text-white focus:border-red-500';
  }
  return 'border-white/15 bg-white/8 text-white focus:border-emerald-500/60 focus:bg-white/10';
};

// --- ACCIÓN PRINCIPAL ---
const confirmarYPagar = () => {
  if (cargandoPago.value) return;
  formTocado.value = true;
  if (todoValido.value) {
    const skipModal = localStorage.getItem('omitirTerminosModal') === 'true';

    if (skipModal) {
      finalizarProcesoDePago();
    } else {
      mostrarModalTerminos.value = true;
    }
  }
};

const aceptarTerminosYProceder = () => {
  if (cargandoPago.value) return;
  if (omitirModalTerminos.value) {
    localStorage.setItem('omitirTerminosModal', 'true');
    haOmitidoTerminos.value = true;
  }
  mostrarModalTerminos.value = false;
  finalizarProcesoDePago();
};

const finalizarProcesoDePago = async () => {
  if (cargandoPago.value) return;
  errorPago.value = '';
  modalError.value = '';
  cargandoPago.value = true;

  const itemsComprados = itemsSeleccionados.value.map(i => ({
    id: i.id,
    tipo: i.tipo,
    cantidad: i.cantidad,
  }));
  tiposUltimaCompra.value = [...new Set(itemsComprados.map(i => i.tipo))];

  try {
    const payload = {
      clave_operacion: obtenerClaveOperacion(),
      novedades_turistas: obtenerViajerosGuardados(),
      items: itemsSeleccionados.value.map(i => ({
        id: i.id,
        tipo: i.tipo,
        cantidad: i.cantidad,
        fecha_reserva: i.fecha_reserva ?? null,
      })),
      ...(requiereEnvio.value ? { envio: envioNormalizado.value } : {}),
    };

    const { data } = await axios.post('api/venta/procesar/', payload);
    const estado = data?.estado_pago;
    resultadoPedido.value = {
      ...data,
      mensaje: data?.mensaje || MENSAJES_ESTADO[estado] || '',
    };

    if (estado === 'Pagado' || estado === 'Simulado') {
      await limpiarCompraConfirmada(itemsComprados);
      modalEstadoAbierto.value = true;
    } else if (estado === 'Pendiente') {
      sessionStorage.setItem('checkout_pending_venta', JSON.stringify({
        venta_id: data.venta_id,
        items: itemsComprados,
        tipos: tiposUltimaCompra.value,
      }));
      modalEstadoAbierto.value = true;
    } else if (estado === 'Fallido') {
      limpiarOperacionPendiente();
      resultadoPedido.value = {
        ...data,
        mensaje: MENSAJES_ESTADO.Fallido,
      };
      modalEstadoAbierto.value = true;
    } else {
      limpiarOperacionPendiente();
      await cargarDesdeBackend();
      modalEstadoAbierto.value = true;
    }
  } catch (error) {
    console.error('Error al procesar el pago:', error);
    const rawVentaId = error?.response?.status === 400 ? error?.response?.data?.venta_id : null;
    const ventaIdPendiente = Array.isArray(rawVentaId) ? rawVentaId[0] : rawVentaId;
    if (ventaIdPendiente) {
      sessionStorage.setItem('checkout_pending_venta', JSON.stringify({
        venta_id: ventaIdPendiente,
        items: itemsComprados,
        tipos: tiposUltimaCompra.value,
      }));
      await consultarPedido({ ventaIdOverride: ventaIdPendiente, iniciarPolling: false });
      modalError.value = extraerMensajeError(
        error,
        'Ya tienes un pedido pendiente de pago para esta compra.'
      );
    } else {
      errorPago.value = extraerMensajeError(
        error,
        'No se pudo registrar el pedido. Puedes reintentar.'
      );
    }
  } finally {
    cargandoPago.value = false;
  }
};

const navegarDesdeModal = (ruta) => {
  detenerPolling();
  modalEstadoAbierto.value = false;
  router.push(ruta);
};

const volverInicio = () => navegarDesdeModal('/');
const irACarrito = () => navegarDesdeModal('/carrito');
const irAReservas = () => navegarDesdeModal('/panel/reservas');
const irAProductos = () => navegarDesdeModal(rolUsuario === 'agencia' ? '/panel/compras' : '/panel/mis-productos');
const irACatalogo = () => navegarDesdeModal('/catalogo/tours');
</script>

<template>
  <div class="min-h-screen bg-[#0a1a0f] text-white font-sans pb-16">
    
    <!-- ── Hero / Header ─────────────────────────────────────────────── -->
    <section class="relative pt-28 pb-10 overflow-hidden">
      <div class="absolute inset-0 bg-gradient-to-b from-[#0f2318] via-[#0a1a0f] to-[#0a1a0f]"></div>
      <div class="absolute top-20 left-1/4 w-80 h-80 rounded-full bg-emerald-500/5 blur-3xl pointer-events-none"></div>
      <div class="absolute bottom-0 right-1/4 w-56 h-56 rounded-full bg-teal-400/5 blur-3xl pointer-events-none"></div>

      <div class="relative z-10 max-w-4xl mx-auto px-6">

        <!-- Botón volver -->
        <button
          @click="router.back()"
          class="group flex items-center gap-2 text-white/40 hover:text-emerald-300 text-sm font-semibold transition-all mb-8 w-fit"
        >
          <svg class="w-4 h-4 group-hover:-translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M10 19l-7-7m0 0l7-7m-7 7h18"/>
          </svg>
          Volver atrás
        </button>

        <!-- Contenido centrado -->
        <div class="text-center">

          <!-- Breadcrumb pasos -->
          <div class="flex items-center justify-center gap-2 mb-8">
            <div class="flex items-center gap-2">
              <div class="w-7 h-7 rounded-full bg-emerald-500/30 flex items-center justify-center">
                <svg class="w-3.5 h-3.5 text-emerald-300" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7"/></svg>
              </div>
              <span class="text-white/40 text-xs font-medium">Carrito</span>
            </div>
            <div class="w-10 h-px bg-white/15"></div>
            <div class="flex items-center gap-2">
              <div class="w-7 h-7 rounded-full bg-emerald-500/30 flex items-center justify-center">
                <svg class="w-3.5 h-3.5 text-emerald-300" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7"/></svg>
              </div>
              <span class="text-white/40 text-xs font-medium">Viajeros</span>
            </div>
            <div class="w-10 h-px bg-white/15"></div>
            <div class="flex items-center gap-2">
              <div class="w-7 h-7 rounded-full bg-emerald-500 flex items-center justify-center shadow-lg shadow-emerald-500/30">
                <span class="text-white text-xs font-black">3</span>
              </div>
              <span class="text-emerald-300 text-xs font-bold">Pago</span>
            </div>
          </div>

          <!-- Título -->
          <div class="inline-flex items-center gap-2 bg-emerald-500/15 backdrop-blur border border-emerald-400/25 text-emerald-300 text-xs font-bold uppercase tracking-widest px-5 py-2 rounded-full mb-6">
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
            </svg>
            Pasarela Segura
          </div>
          <h1 class="text-4xl sm:text-5xl font-black text-white mb-4 leading-tight">
            Finaliza tu
            <span class="text-transparent bg-clip-text bg-gradient-to-r from-emerald-300 via-teal-200 to-lime-300"> Compra</span>
          </h1>
          <p class="text-white/50 text-base max-w-xl mx-auto mb-6 leading-relaxed">
            Revisa los artículos antes de registrar tu pedido. El servidor calculará el importe definitivo.
          </p>

          <!-- Trust badge -->
          <div class="inline-flex items-center gap-2.5 bg-white/5 border border-white/10 text-white/50 text-xs px-5 py-2.5 rounded-2xl mx-auto">
            <svg class="w-4 h-4 text-emerald-400 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>
            </svg>
            <span>Pago mediante checkout alojado de Wompi.</span>
          </div>

        </div><!-- /text-center -->
      </div><!-- /container -->
    </section>

    <!-- Layout Dividido (Desktop: 60/40, Mobile: Stack) -->
    <main class="max-w-6xl mx-auto px-5 lg:px-8 pt-8 lg:pt-12 relative z-10">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-12 items-start">
        
        <!-- 2. Panel Izquierdo: Formularios (60% -> col-span-7) -->
        <div class="lg:col-span-7 space-y-8">
          
          <!-- SECCIÓN 1: Dirección de Entrega (CONDICIONAL) -->
          <section v-if="requiereEnvio" class="bg-white/5 rounded-2xl shadow-sm border border-white/10 p-6 sm:p-8 backdrop-blur-sm">
            <h2 class="text-lg font-bold text-white mb-6 flex items-center gap-3">
               <span class="w-7 h-7 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-black text-xs border border-emerald-500/40">1</span>
               Dirección de Entrega
            </h2>
            
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-5">
              
              <!-- Nombre -->
              <div class="sm:col-span-2">
                <label class="block text-[11px] font-bold text-white/50 uppercase tracking-wider mb-2">Nombre Completo *</label>
                <input type="text" v-model="envio.nombre" maxlength="150"
                       :disabled="cargandoPago"
                       :class="['w-full rounded-xl px-4 py-3 text-sm outline-none transition-all border ring-4 ring-transparent placeholder-white/30 disabled:opacity-50 disabled:cursor-not-allowed', getClassInput(envio.nombre.trim().length >= 3)]" 
                       placeholder="Ej: Juan Pérez">
                <p v-if="formTocado && envio.nombre.trim().length < 3" class="text-red-400 text-xs mt-1 font-medium">Requerido</p>
              </div>

              <!-- Teléfono -->
              <div>
                <label class="block text-[11px] font-bold text-white/50 uppercase tracking-wider mb-2">Teléfono Celular *</label>
                <input type="tel" v-model="envio.telefono" maxlength="30"
                       :disabled="cargandoPago"
                       :class="['w-full rounded-xl px-4 py-3 text-sm outline-none transition-all border ring-4 ring-transparent placeholder-white/30 disabled:opacity-50 disabled:cursor-not-allowed', getClassInput(envio.telefono.trim().length >= 7)]" 
                       placeholder="Ej: 300 123 4567">
                <p v-if="formTocado && envio.telefono.trim().length < 7" class="text-red-400 text-xs mt-1 font-medium">Requerido</p>
              </div>

              <!-- Ciudad -->
              <div>
                <label class="block text-[11px] font-bold text-white/50 uppercase tracking-wider mb-2">Ciudad *</label>
                <div class="relative">
                    <select v-model="envio.ciudad" 
                            :disabled="cargandoPago"
                            :class="['w-full rounded-xl px-4 py-3 text-sm outline-none transition-all border ring-4 ring-transparent appearance-none cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed', getClassInput(envio.ciudad.trim().length >= 2)]">
                        <option value="" disabled class="bg-[#0f2318] text-white">Selecciona tu ciudad</option>
                        <option value="Bogotá" class="bg-[#0f2318]">Bogotá D.C.</option>
                        <option value="Medellín" class="bg-[#0f2318]">Medellín</option>
                        <option value="Cali" class="bg-[#0f2318]">Cali</option>
                        <option value="Barranquilla" class="bg-[#0f2318]">Barranquilla</option>
                        <option value="Cartagena" class="bg-[#0f2318]">Cartagena</option>
                        <option value="Leticia" class="bg-[#0f2318]">Leticia</option>
                        <option value="Otra" class="bg-[#0f2318]">Otra ciudad/municipio</option>
                    </select>
                    <div class="absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-white/40">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7"/></svg>
                    </div>
                </div>
                <p v-if="formTocado && envio.ciudad.trim().length < 2" class="text-red-400 text-xs mt-1 font-medium">Seleccione una ciudad</p>
              </div>

              <!-- Dirección -->
              <div class="sm:col-span-2">
                <label class="block text-[11px] font-bold text-white/50 uppercase tracking-wider mb-2">Dirección *</label>
                <input type="text" v-model="envio.direccion" maxlength="255"
                       :disabled="cargandoPago"
                       :class="['w-full rounded-xl px-4 py-3 text-sm outline-none transition-all border ring-4 ring-transparent placeholder-white/30 disabled:opacity-50 disabled:cursor-not-allowed', getClassInput(envio.direccion.trim().length >= 5)]" 
                       placeholder="Ej: Carrera 10 # 20 - 30">
                <p v-if="formTocado && envio.direccion.trim().length < 5" class="text-red-400 text-xs mt-1 font-medium">Ingresa una dirección válida</p>
              </div>

              <!-- Apto (Opcional) -->
              <div class="sm:col-span-2">
                <label class="block text-[11px] font-bold text-white/50 uppercase tracking-wider mb-2">Apto / Torre / Barrio <span class="text-white/30 normal-case font-medium">(Opcional)</span></label>
                <input type="text" v-model="envio.apto" maxlength="120"
                       :disabled="cargandoPago"
                       class="w-full rounded-xl px-4 py-3 text-sm outline-none transition-all border border-white/15 bg-white/8 text-white focus:border-emerald-500/60 focus:bg-white/10 placeholder-white/30 disabled:opacity-50 disabled:cursor-not-allowed" 
                       placeholder="Datos adicionales">
              </div>

            </div>
          </section>

          <section class="bg-white/5 rounded-2xl border border-white/10 p-6 sm:p-8">
            <h2 class="text-lg font-bold mb-3">Confirmación del pedido</h2>
            <p class="text-white/60 text-sm">El pago se realiza en el checkout de Wompi cuando está habilitado. El pedido se confirma después de recibir la notificación verificada. Las demostraciones se identifican como pagos de prueba.</p>
            <p v-if="errorPago" role="alert" class="text-red-400 mt-4">{{ errorPago }}</p>
          </section>

        </div>

        <!-- 3. Panel Derecho: Resumen (40% -> col-span-5) -->
        <div class="lg:col-span-5 md:sticky md:top-28">
           <section class="bg-white/5 rounded-2xl shadow-sm border border-white/10 overflow-hidden flex flex-col backdrop-blur-sm">
              
              <!-- Title -->
              <div class="p-6 bg-white/5 border-b border-white/10">
                 <h2 class="text-lg font-bold text-white">Resumen de Compra</h2>
              </div>
              
              <!-- Lista Corta de Productos (Scroll sutil si son muchos) -->
              <div class="p-6 max-h-[35vh] overflow-y-auto space-y-4">
                 
                 <!-- Lista de tours -->
                 <div v-for="tour in toursSeleccionados" :key="'t-'+tour.id" class="flex gap-4">
                    <div class="w-16 h-16 rounded-lg bg-[#0f2318] flex-shrink-0 overflow-hidden border border-white/10">
                        <img v-if="tour.imagen" :src="tour.imagen" class="w-full h-full object-cover">
                    </div>
                    <div class="flex-1 min-w-0 flex flex-col justify-center">
                        <p class="text-sm font-bold text-white line-clamp-2 leading-tight">{{ tour.nombre }}</p>
                        <p class="text-xs text-white/50 mt-1">Tour · Cant: {{ tour.cantidad }}</p>
                    </div>
                    <div class="flex-shrink-0 font-bold text-sm text-white flex items-center">
                        {{ formatPrecio(tour.precio * tour.cantidad) }}
                    </div>
                 </div>

                 <!-- Lista de productos -->
                 <div v-for="prod in productosSeleccionados" :key="'p-'+prod.id" class="flex gap-4">
                    <div class="w-16 h-16 rounded-lg bg-[#0f2318] flex-shrink-0 overflow-hidden border border-white/10">
                        <img v-if="prod.imagen" :src="prod.imagen" class="w-full h-full object-cover">
                    </div>
                    <div class="flex-1 min-w-0 flex flex-col justify-center">
                        <p class="text-sm font-bold text-white line-clamp-2 leading-tight">{{ prod.nombre }}</p>
                        <p class="text-xs text-white/50 mt-1">Producto · Cant: {{ prod.cantidad }}</p>
                    </div>
                    <div class="flex-shrink-0 font-bold text-sm text-white flex items-center">
                        {{ formatPrecio(prod.precio * prod.cantidad) }}
                    </div>
                 </div>

                 <!-- Si el carrito está vacío (ej. test), mostrar mockup genérico para evitar layout roto -->
                 <div v-if="(!toursSeleccionados || toursSeleccionados.length === 0) && (!productosSeleccionados || productosSeleccionados.length === 0)" class="flex gap-4">
                    <div class="w-16 h-16 rounded-lg bg-[#0f2318] flex-shrink-0 border border-white/10"></div>
                    <div class="flex-1">
                        <p class="text-sm font-bold text-white">Cargando carrito...</p>
                        <p class="text-xs text-white/40 mt-1">O no hay items</p>
                    </div>
                 </div>
              </div>

              <!-- Desglose (Subtotales y Total) -->
              <div class="p-6 border-t border-white/10 bg-white/5 space-y-3">
                 <div class="flex justify-between text-sm text-white/70">
                     <span>Subtotal</span>
                     <span class="font-semibold text-white">{{ formatPrecio(subtotalTours + subtotalProductos) }}</span>
                 </div>
                 <div v-if="requiereEnvio" class="flex justify-between text-sm text-white/70">
                     <span>Costo de Envío</span>
                     <span class="font-semibold text-emerald-400">Por cotizar</span>
                 </div>
                 <div v-if="toursSeleccionados && toursSeleccionados.length > 0" class="flex justify-between text-sm text-white/70">
                     <span>Aporte Ecológico</span>
                     <span class="font-semibold text-emerald-400">{{ formatPrecio(tarifaEcologica) }}</span>
                 </div>
                 
                 <!-- Divider -->
                 <div class="h-px w-full bg-white/10 my-4"></div>

                 <!-- TOTAL (Destacado) -->
                 <div class="flex justify-between items-end">
                     <span class="text-sm font-bold text-white/50 uppercase tracking-widest">Total estimado</span>
                     <span class="text-3xl font-black text-white leading-none">{{ formatPrecio(totalFinal) }}</span>
                 </div>
                 <p class="text-[10px] text-white/40 text-right mt-1 w-full">Incluye impuestos locales (IVA)</p>
              </div>

              <!-- CTA PRINCIPAL -->
              <div class="p-6 pt-0 bg-white/5">
                  <!-- Mostrar alerta visual si se intenta dar clic estando form inválido y tocado -->
                  <div v-if="formTocado && !todoValido" class="mb-4 bg-red-900/20 border border-red-500/30 text-red-300 text-[11px] font-bold p-3 rounded-xl flex items-start gap-2">
                      <svg class="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
                      Por favor, completa correctamente todos los campos obligatorios antes de continuar.
                  </div>

                  <!-- Botón Deshabilitado visualmente y lógicamente -->
                  <button @click="confirmarYPagar"
                          :disabled="cargandoPago" 
                          :class="['w-full py-4 rounded-xl font-black text-[15px] transition-all flex justify-center items-center gap-2', 
                                   todoValido && !cargandoPago
                                     ? 'bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white shadow-lg shadow-emerald-500/20 active:scale-[0.98]' 
                                     : 'bg-white/10 text-white/30 cursor-not-allowed border border-white/10']">
                      
                      <template v-if="cargandoPago">
                          <svg class="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                          </svg>
                          Procesando de forma segura...
                      </template>
                      <template v-else>
                          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/></svg> 
                          Registrar Pedido
                      </template>
                  </button>

                  <!-- Botón para ver términos si ya fueron omitidos -->
                  <button v-if="haOmitidoTerminos" 
                          @click="mostrarModalTerminos = true" 
                          class="w-full mt-3 py-3 border border-dashed border-white/20 hover:border-emerald-500/40 hover:bg-emerald-500/5 text-white/40 hover:text-emerald-400 rounded-xl text-xs font-bold transition-all flex items-center justify-center gap-2">
                      <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
                          <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                      Ver Términos y Condiciones de Compra
                  </button>


                  <p class="text-center text-[10px] font-medium text-white/30 mt-4 leading-relaxed">
                      Los datos de tarjetas se introducen únicamente en el checkout de Wompi.
                  </p>
              </div>

           </section>
        </div>

      </div>
    </main>

    <!-- MODAL DE TÉRMINOS Y CONDICIONES Y POLÍTICAS DE CANCELACIÓN -->
    <div v-if="mostrarModalTerminos" class="fixed inset-0 z-[100] flex items-center justify-center p-4">
        <!-- Overlay blur -->
        <div class="absolute inset-0 bg-[#0a1a0f]/90 backdrop-blur-md transition-opacity" @click="mostrarModalTerminos = false"></div>
        
        <!-- Contenido Modal -->
        <div class="relative bg-[#0f2318] border border-white/10 rounded-3xl shadow-2xl w-full max-w-2xl max-h-[90vh] overflow-hidden flex flex-col animate-fade-in-up">
            
            <!-- Header -->
            <div class="p-6 border-b border-white/10 flex items-center justify-between bg-white/5">
                <h3 class="text-xl font-black text-white flex items-center gap-3">
                    <svg class="w-6 h-6 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    Términos y Condiciones de Compra
                </h3>
                <button @click="mostrarModalTerminos = false" class="text-white/40 hover:text-white transition-colors">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" /></svg>
                </button>
            </div>

            <!-- Scrollable Content -->
            <div class="p-8 overflow-y-auto space-y-8 scrollbar-thin scrollbar-thumb-white/10 scrollbar-track-transparent">
                
                <p class="text-white/60 text-sm leading-relaxed">
                    Antes de proceder con el pago, por favor lee detenidamente nuestras políticas de cancelación y devoluciones. Al continuar, aceptas los
                    <router-link to="/terminos" target="_blank" rel="noopener noreferrer" class="text-emerald-400 underline hover:text-emerald-300">Términos y Condiciones</router-link>
                    y la
                    <router-link to="/privacidad" target="_blank" rel="noopener noreferrer" class="text-emerald-400 underline hover:text-emerald-300">Política de Privacidad</router-link>:
                </p>

                <!-- Paquetes -->
                <div class="space-y-4">
                    <h4 class="text-emerald-400 font-bold uppercase tracking-widest text-xs flex items-center gap-2">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2m0 0a2 2 0 012 2v1a2 2 0 011.21 1.17M14.243 11a4.5 4.5 0 119 0H21m-6-1.5l1.5 1.5-1.5 1.5" /></svg>
                        Servicios y Paquetes Turísticos
                    </h4>
                    <div class="bg-white/5 border border-white/5 rounded-2xl p-5 space-y-3">
                        <p class="text-white/80 text-sm font-medium">Las penalizaciones por cancelación se aplican según la anticipación a la fecha del viaje:</p>
                        <ul class="space-y-2.5">
                            <li class="flex items-center gap-3 text-sm text-white/50">
                                <div class="w-1.5 h-1.5 rounded-full bg-emerald-500"></div>
                                <span class="flex-1"><strong class="text-white">30 o más días antes:</strong> Reembolso del 100%.</span>
                            </li>
                            <li class="flex items-center gap-3 text-sm text-white/50">
                                <div class="w-1.5 h-1.5 rounded-full bg-yellow-500"></div>
                                <span class="flex-1"><strong class="text-white">15 a 29 días antes:</strong> Reembolso del 80% del valor pagado.</span>
                            </li>
                            <li class="flex items-center gap-3 text-sm text-white/50">
                                <div class="w-1.5 h-1.5 rounded-full bg-orange-500"></div>
                                <span class="flex-1"><strong class="text-white">7 a 14 días antes:</strong> Reembolso del 40% del valor pagado.</span>
                            </li>
                            <li class="flex items-center gap-3 text-sm text-white/50">
                                <div class="w-1.5 h-1.5 rounded-full bg-red-500"></div>
                                <span class="flex-1"><strong class="text-white">Menos de 7 días (0 a 6 días):</strong> Sin reembolso (los cupos se liberan al cancelar).</span>
                            </li>
                        </ul>
                        <p class="text-xs text-amber-300/90 pt-2 border-t border-white/10">
                            Las devoluciones monetarias de pedidos pagados requieren conciliación con soporte (no son automáticas).
                        </p>
                    </div>
                </div>

                <!-- Productos -->
                <div class="space-y-4">
                    <h4 class="text-emerald-400 font-bold uppercase tracking-widest text-xs flex items-center gap-2">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" /></svg>
                        Productos Físicos
                    </h4>
                    <div class="bg-white/5 border border-white/5 rounded-2xl p-5 space-y-3">
                        <ul class="space-y-4">
                            <li class="flex items-start gap-4">
                                <svg class="w-5 h-5 text-emerald-500 mt-0.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                                <p class="text-sm text-white/50 leading-relaxed">Solo se permite la cancelación sin costo si el producto está en estado <span class="text-white font-bold">"Pendiente de Empaque"</span> (sujeto a conciliación si ya fue cobrado).</p>
                            </li>
                            <li class="flex items-start gap-4">
                                <svg class="w-5 h-5 text-orange-400 mt-0.5 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>
                                <p class="text-sm text-white/50 leading-relaxed">En estados <span class="text-white font-bold">"Enviado"</span>, <span class="text-white font-bold">"En Tránsito"</span> o <span class="text-white font-bold">"Llegó"</span>, deberás esperar la entrega para solicitar una devolución (derecho de retracto dentro de 5 días hábiles conforme a la Ley 1480 de 2011).</p>
                            </li>
                        </ul>
                    </div>
                </div>

                <!-- Checkbox Omitir -->
                <label class="flex items-center gap-3 p-4 bg-emerald-500/5 border border-emerald-500/20 rounded-2xl cursor-pointer group hover:bg-emerald-500/10 transition-all">
                    <input type="checkbox" v-model="omitirModalTerminos" class="w-5 h-5 rounded border-white/20 bg-white/5 text-emerald-500 focus:ring-emerald-500 cursor-pointer">
                    <span class="text-sm text-white/70 font-medium group-hover:text-white transition-colors">No volver a mostrar en futuras reservas</span>
                </label>

            </div>

            <!-- Footer -->
            <div class="p-6 bg-white/5 border-t border-white/10 flex flex-col sm:flex-row gap-4">
                <button @click="mostrarModalTerminos = false" 
                        class="flex-1 px-8 py-4 rounded-xl border border-white/10 text-white/60 font-bold hover:bg-white/5 hover:text-white transition-all order-2 sm:order-1">
                    Cancelar
                </button>
                <button @click="aceptarTerminosYProceder"
                        :disabled="cargandoPago"
                        class="flex-1 px-8 py-4 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 text-white font-black shadow-lg shadow-emerald-500/20 hover:scale-[1.02] active:scale-[0.98] transition-all order-1 sm:order-2 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100">
                    {{ cargandoPago ? 'Procesando...' : 'Aceptar y Registrar Pedido' }}
                </button>
            </div>
            
        </div>
    </div>

    <!-- MODAL DE ESTADO DEL PEDIDO / PAGO -->
    <div v-if="modalEstadoAbierto" class="fixed inset-0 z-[100] flex items-center justify-center p-4" role="dialog" aria-modal="true" aria-labelledby="modal-estado-titulo">
        <!-- Overlay blur -->
        <div class="absolute inset-0 bg-[#0a1a0f]/80 backdrop-blur-sm transition-opacity"></div>
        
        <!-- Contenido Modal -->
        <div class="relative z-10 bg-[#0f2318] border border-white/10 rounded-3xl shadow-2xl w-full max-w-md p-8 text-center animate-fade-in-up">
            <!-- Icono por estado -->
            <div :class="['mx-auto w-20 h-20 rounded-full flex items-center justify-center mb-5 relative', estadoModalConfig.iconoBg]">
                <div v-if="resultadoPedido?.estado_pago === 'Pendiente'" class="absolute inset-0 rounded-full border border-amber-400/30 animate-ping"></div>
                <svg v-if="resultadoPedido?.estado_pago === 'Pagado' || resultadoPedido?.estado_pago === 'Simulado'"
                     :class="['w-10 h-10', estadoModalConfig.iconoText]" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.5">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
                </svg>
                <svg v-else-if="resultadoPedido?.estado_pago === 'Pendiente'"
                     :class="['w-10 h-10', estadoModalConfig.iconoText]" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <svg v-else-if="resultadoPedido?.estado_pago === 'Fallido'"
                     :class="['w-10 h-10', estadoModalConfig.iconoText]" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.5">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
                <svg v-else-if="resultadoPedido?.estado_pago === 'Revision'"
                     :class="['w-10 h-10', estadoModalConfig.iconoText]" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
                <svg v-else
                     :class="['w-10 h-10', estadoModalConfig.iconoText]" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="2.2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
            </div>

            <!-- Badge de estado -->
            <span :class="['inline-flex items-center px-3 py-1 rounded-full text-[11px] font-bold uppercase tracking-wider border mb-3', estadoModalConfig.badgeClass]">
                {{ estadoModalConfig.badge }}
            </span>

            <h3 id="modal-estado-titulo" class="text-2xl font-black text-white mb-2">{{ estadoModalConfig.titulo }}</h3>
            <p class="text-white/70 text-sm mb-4 leading-relaxed">
                {{ resultadoPedido?.mensaje }}
            </p>

            <!-- Detalle del pedido -->
            <div class="bg-white/5 border border-white/10 rounded-2xl p-3.5 mb-5 text-xs text-white/75 space-y-1.5">
                <div class="flex items-center justify-between">
                    <span class="text-white/45">Pedido</span>
                    <span class="font-bold text-white">#{{ resultadoPedido?.venta_id ?? '—' }}</span>
                </div>
                <div class="flex items-center justify-between">
                    <span class="text-white/45">Total calculado</span>
                    <span class="font-bold text-white">{{ formatPrecio(resultadoPedido?.total) }} {{ resultadoPedido?.moneda || 'COP' }}</span>
                </div>
                <div v-if="resultadoPedido?.estado_pago === 'Pendiente' && resultadoPedido?.vence_en" class="flex items-center justify-between">
                    <span class="text-white/45">Vence en</span>
                    <span class="font-semibold text-amber-200">{{ formatearFechaHoraColombia(resultadoPedido.vence_en) }}</span>
                </div>
            </div>

            <!-- Estado de polling en retorno de Wompi -->
            <p v-if="resultadoPedido?.estado_pago === 'Pendiente' && pollingActivo" class="text-xs text-amber-200/80 mb-4 flex items-center justify-center gap-2">
                <svg class="animate-spin w-3.5 h-3.5" fill="none" viewBox="0 0 24 24">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
                </svg>
                Verificando confirmación automática con Wompi...
            </p>

            <!-- Error visible dentro del modal -->
            <div v-if="modalError" role="alert" class="mb-4 rounded-xl bg-red-500/15 border border-red-400/30 px-4 py-3 text-xs text-red-200 font-medium text-left">
                {{ modalError }}
            </div>

            <!-- Acciones según estado -->
            <div class="space-y-3">
                <template v-if="resultadoPedido?.estado_pago === 'Pendiente'">
                    <button v-if="esUrlWompiSegura(resultadoPedido?.checkout_url)"
                            type="button"
                            @click="irAWompi"
                            :disabled="redirigiendoWompi || consultandoPedido || cancelandoPedido"
                            class="w-full rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white py-3.5 font-bold transition-all disabled:opacity-50 disabled:cursor-not-allowed">
                        {{ redirigiendoWompi ? 'Redirigiendo a Wompi...' : 'Continuar en Wompi' }}
                    </button>
                    <button type="button"
                            @click="consultarPedido()"
                            :disabled="consultandoPedido || cancelandoPedido"
                            class="w-full rounded-xl bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-400/30 text-emerald-200 py-3 font-bold text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed">
                        {{ consultandoPedido ? 'Consultando estado...' : 'Consultar estado ahora' }}
                    </button>
                    <button type="button"
                            @click="cancelarPedidoPendiente"
                            :disabled="consultandoPedido || cancelandoPedido"
                            class="w-full rounded-xl bg-red-500/10 hover:bg-red-500/20 border border-red-400/25 text-red-300 py-3 font-bold text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed">
                        {{ cancelandoPedido ? 'Cancelando pedido...' : 'Cancelar pedido pendiente' }}
                    </button>
                </template>

                <template v-else-if="resultadoPedido?.estado_pago === 'Pagado' || resultadoPedido?.estado_pago === 'Simulado'">
                    <button v-if="mostrarBotonReservas"
                            type="button"
                            @click="irAReservas"
                            class="w-full rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white py-3.5 font-bold transition-all">
                        Ver mis reservas
                    </button>
                    <button v-if="mostrarBotonProductos"
                            type="button"
                            @click="irAProductos"
                            class="w-full rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-white py-3.5 font-bold transition-colors">
                        Ver mis productos
                    </button>
                </template>

                <template v-else-if="resultadoPedido?.estado_pago === 'Fallido'">
                    <button type="button"
                            @click="reintentarPago"
                            class="w-full rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white py-3.5 font-bold transition-all">
                        Reintentar pago
                    </button>
                    <button type="button"
                            @click="irACarrito"
                            class="w-full rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-white py-3.5 font-bold transition-colors">
                        Volver al carrito
                    </button>
                </template>

                <template v-else-if="resultadoPedido?.estado_pago === 'Reembolsado'">
                    <button type="button"
                            @click="irACatalogo"
                            class="w-full rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-white py-3.5 font-bold transition-colors">
                        Ir al catálogo
                    </button>
                </template>

                <button type="button"
                        @click="volverInicio"
                        class="w-full bg-white/5 hover:bg-emerald-500/20 border border-white/10 hover:border-emerald-500/40 text-white py-3.5 rounded-xl font-bold transition-colors">
                    Volver al inicio
                </button>
            </div>
        </div>
    </div>

  </div>
</template>

<style scoped>
/* Eliminar flechas de inputs numéricos si los hubiera, 
   o ajustes menores custom */
input[type='number']::-webkit-inner-spin-button, 
input[type='number']::-webkit-outer-spin-button { 
    -webkit-appearance: none; 
    margin: 0; 
}
.line-clamp-2 {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    overflow: hidden;
}
</style>
