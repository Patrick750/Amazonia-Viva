import { ref } from 'vue';
import axios from '@/api/axios';
import { useNotificacion } from './useNotificacion';
import { useCarrito } from './useCarrito';

// Estado Global para uso como Singleton
const tours = ref([]);
const productos = ref([]);
const categoriasTours = ref([]);

const cargandoTours = ref(false);
const cargandoProductos = ref(false);
const cargandoCategorias = ref(false);

const errorTours = ref(null);
const errorProductos = ref(null);
const totalTours = ref(0);
const totalPaginasTours = ref(1);
const totalProductos = ref(0);
const totalPaginasProductos = ref(1);

export function useCatalogo() {
    const { mostrarNotificacion } = useNotificacion();
    const { itemsCarrito, agregarItem } = useCarrito();

    const cargarTours = async (opciones = 1) => {
        cargandoTours.value = true;
        errorTours.value = null;
        try {
            const opts = typeof opciones === 'object' && opciones !== null
                ? opciones
                : { page: opciones };
            const params = {
                page: opts.page || 1,
                ...(opts.page_size ? { page_size: opts.page_size } : {}),
                ...(opts.tipo ? { tipo: opts.tipo } : {}),
                ...(opts.agencia_id ? { agencia_id: opts.agencia_id } : {}),
            };
            const res = await axios.get('api/catalogo/tours/', { params });
            if (res.data && Array.isArray(res.data.results)) {
                tours.value = res.data.results;
                totalTours.value = res.data.count ?? res.data.results.length;
                totalPaginasTours.value = res.data.total_pages ?? 1;
            } else {
                tours.value = Array.isArray(res.data) ? res.data : [];
                totalTours.value = tours.value.length;
                totalPaginasTours.value = 1;
            }
        } catch (e) {
            errorTours.value = 'No se pudieron cargar los tours.';
        } finally {
            cargandoTours.value = false;
        }
    };

    const cargarTodosTours = async ({ tipo = null, agencia_id = null } = {}) => {
        cargandoTours.value = true;
        errorTours.value = null;
        try {
            const baseParams = {
                page: 1,
                page_size: 100,
                ...(tipo ? { tipo } : {}),
                ...(agencia_id ? { agencia_id } : {}),
            };
            const res = await axios.get('api/catalogo/tours/', { params: baseParams });
            if (res.data && Array.isArray(res.data.results)) {
                const acumulados = [...res.data.results];
                const totalPages = Math.min(Number(res.data.total_pages || 1), 20);
                for (let p = 2; p <= totalPages; p++) {
                    const nextRes = await axios.get('api/catalogo/tours/', {
                        params: { ...baseParams, page: p },
                    });
                    if (Array.isArray(nextRes.data?.results)) {
                        acumulados.push(...nextRes.data.results);
                    }
                }
                tours.value = acumulados;
                totalTours.value = res.data.count ?? acumulados.length;
                totalPaginasTours.value = res.data.total_pages ?? 1;
            } else {
                tours.value = Array.isArray(res.data) ? res.data : [];
                totalTours.value = tours.value.length;
                totalPaginasTours.value = 1;
            }
        } catch (e) {
            errorTours.value = 'No se pudieron cargar los tours.';
        } finally {
            cargandoTours.value = false;
        }
    };

    const cargarProductos = async (tipo = null) => {
        cargandoProductos.value = true;
        errorProductos.value = null;
        try {
            const params = tipo ? { tipo } : {};
            const res = await axios.get('api/catalogo/productos/', { params });
            if (res.data && Array.isArray(res.data.results)) {
                productos.value = res.data.results;
                totalProductos.value = res.data.count ?? res.data.results.length;
                totalPaginasProductos.value = res.data.total_pages ?? 1;
            } else {
                productos.value = Array.isArray(res.data) ? res.data : [];
                totalProductos.value = productos.value.length;
                totalPaginasProductos.value = 1;
            }
        } catch (e) {
            errorProductos.value = 'No se pudieron cargar los productos.';
        } finally {
            cargandoProductos.value = false;
        }
    };

    const cargarCategorias = async () => {
        if (categoriasTours.value.length > 0) return; // Evitar recargar
        cargandoCategorias.value = true;
        try {
            const res = await axios.get('api/categorias-paquetes/');
            categoriasTours.value = res.data;
        } catch (e) {
            console.error('Error al cargar categorias de tours:', e);
        } finally {
            cargandoCategorias.value = false;
        }
    };

    const obtenerTourPorId = async (id) => {
        try {
            const res = await axios.get(`api/catalogo/tours/${id}/`);
            return res.data;
        } catch (e) {
            console.error('Error al obtener tour:', e);
            return null;
        }
    };

    const obtenerProductoPorId = async (id) => {
        try {
            const res = await axios.get(`api/catalogo/productos/${id}/`);
            return res.data;
        } catch (e) {
            console.error('Error al obtener producto:', e);
            return null;
        }
    };

    const toggleFavorito = async (id, tipo = 'paquete') => {
        try {
            const data = tipo === 'producto' ? { producto: id } : { paquetes: id };
            await axios.post('api/favoritos/', data);
            mostrarNotificacion('Agregado a favoritos', 'exito');
            return true;
        } catch (e) {
            console.error('Error al toggle favorito:', e);
            return false;
        }
    };

    /**
     * Agrega un ítem al carrito local (localStorage via useCarrito) y sincroniza con el backend.
     * @param {number} id - ID del item
     * @param {number} precio - Precio unitario
     * @param {'paquete'|'producto'} tipo
     * @param {Object} extra - Datos adicionales { nombre, imagen, subtitulo, fecha_reserva, stock }
     * @returns {Promise<boolean>}
     */
    const agregarAlCarrito = async (id, precio, tipo = 'paquete', extra = {}) => {
        const existente = itemsCarrito.value.find(i => i.id === id && i.tipo === tipo);
        const nuevaCantidad = existente ? (Number(existente.cantidad) || 1) + 1 : 1;
        const token = localStorage.getItem('token');

        if (token) {
            const data = tipo === 'producto'
                ? { producto: id, precio, cantidad: nuevaCantidad }
                : {
                    paquetes: id,
                    precio,
                    cantidad: nuevaCantidad,
                    fecha_reserva: extra.fecha_reserva ?? existente?.fecha_reserva ?? null,
                };

            try {
                const res = await axios.post('api/carrito/', data);
                if (existente) {
                    existente.cantidad = res.data?.cantidad ?? nuevaCantidad;
                    if (res.data?.id) existente.db_id = res.data.id;
                    if (res.data?.fecha_reserva !== undefined) existente.fecha_reserva = res.data.fecha_reserva;
                    if (extra.stock !== undefined && extra.stock !== null && !Number.isNaN(Number(extra.stock))) {
                        existente.stock = Number(extra.stock);
                    }
                    existente.precio = precio;
                } else {
                    agregarItem({
                        id,
                        precio,
                        tipo,
                        nombre: extra.nombre || 'Ítem',
                        imagen: extra.imagen || null,
                        subtitulo: extra.subtitulo || '',
                        fecha_reserva: res.data?.fecha_reserva ?? extra.fecha_reserva ?? null,
                        tipo_paquete: extra.tipo_paquete || null,
                        fecha_realizacion: extra.fecha_realizacion || null,
                        stock: extra.stock ?? null,
                        db_id: res.data?.id ?? null,
                        cantidad: res.data?.cantidad ?? 1,
                    });
                }
                mostrarNotificacion('¡Agregado al carrito!', 'exito');
                return true;
            } catch (err) {
                console.error('Error al sincronizar ítem con el servidor:', err);
                const errData = err?.response?.data;
                const msg = (typeof errData?.error === 'string' && errData.error)
                    || (Array.isArray(errData?.error) && errData.error[0])
                    || errData?.detail
                    || 'No se pudo agregar al carrito.';
                mostrarNotificacion(msg, 'error');
                return false;
            }
        }

        const stockLimit = extra.stock !== undefined && extra.stock !== null && !Number.isNaN(Number(extra.stock))
            ? Number(extra.stock)
            : (typeof existente?.stock === 'number' ? existente.stock : null);
        if (stockLimit !== null && Number.isFinite(stockLimit) && nuevaCantidad > stockLimit) {
            mostrarNotificacion('No hay más cupos o stock disponible.', 'error');
            return false;
        }

        const agregado = agregarItem({
            id,
            precio,
            tipo,
            nombre: extra.nombre || 'Ítem',
            imagen: extra.imagen || null,
            subtitulo: extra.subtitulo || '',
            fecha_reserva: extra.fecha_reserva || null,
            tipo_paquete: extra.tipo_paquete || null,
            fecha_realizacion: extra.fecha_realizacion || null,
            stock: extra.stock ?? null,
        });

        if (!agregado) {
            mostrarNotificacion('No hay más cupos o stock disponible.', 'error');
            return false;
        }

        mostrarNotificacion('¡Agregado al carrito!', 'exito');
        return true;
    };

    /**
     * Consulta cupos disponibles para un paquete en una fecha dada.
     * @param {number} paqueteId
     * @param {string} fecha - Formato YYYY-MM-DD
     */
    const obtenerCuposDisponibles = async (paqueteId, fecha = null) => {
        try {
            const params = fecha ? `?fecha=${fecha}` : '';
            const res = await axios.get(`api/cupos/${paqueteId}/${params}`);
            return res.data;
        } catch (e) {
            console.error('Error al obtener cupos:', e);
            return null;
        }
    };


    /**
     * Actualiza el stock local tras una venta exitosa para feedback inmediato.
     */
    const actualizarStockLocal = (itemsVendidos) => {
        itemsVendidos.forEach(item => {
            if (item.tipo === 'producto') {
                const target = productos.value.find(p => p.id === item.id);
                if (target) target.stock = Math.max(0, target.stock - item.cantidad);
            } else {
                const target = tours.value.find(t => t.id === item.id);
                if (target && target.cupos_disponibles !== undefined) {
                    target.cupos_disponibles = Math.max(0, target.cupos_disponibles - item.cantidad);
                }
            }
        });
    };


    return { 
        tours, productos, categoriasTours,
        cargandoTours, cargandoProductos, cargandoCategorias,
        errorTours, errorProductos, totalTours, totalPaginasTours,
        totalProductos, totalPaginasProductos,
        cargarTours, cargarTodosTours, cargarProductos, cargarCategorias,
        obtenerTourPorId, obtenerProductoPorId, toggleFavorito,
        agregarAlCarrito, obtenerCuposDisponibles, actualizarStockLocal
    };
}
