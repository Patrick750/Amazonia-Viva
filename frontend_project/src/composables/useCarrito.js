import { ref, computed, watch } from 'vue';
import axios from '@/api/axios';

// ── Estado Global Singleton ──────────────────────────────────────────────────
const itemsCarrito = ref([]);

/**
 * Obtiene la clave de localStorage específica para el usuario.
 * Si no hay usuario, usa una clave de invitado.
 */
const getStorageKey = () => {
    const email = (localStorage.getItem('email') || '').trim().toLowerCase();
    return email ? `carrito_amazonia_${email}` : 'carrito_amazonia_invitado';
};

// Cargamos el carrito inicial
const initLocal = () => {
    const key = getStorageKey();
    const saved = localStorage.getItem(key);
    if (saved) {
        try {
            const parsed = JSON.parse(saved);
            itemsCarrito.value = parsed.map(i => ({ seleccionado: true, ...i }));
        } catch { itemsCarrito.value = []; }
    } else {
        itemsCarrito.value = [];
    }
};

// Inicialización inmediata (para cuando el módulo se carga)
initLocal();

// Persistimos en localStorage cada vez que el estado cambia
watch(itemsCarrito, (nuevo) => {
    localStorage.setItem(getStorageKey(), JSON.stringify(nuevo));
}, { deep: true });

// ── Composable ───────────────────────────────────────────────────────────────
export function useCarrito() {

    // ── Getters computados ────────────────────────────────────────────
    const tours = computed(() => itemsCarrito.value.filter(i => i.tipo === 'paquete'));
    const productos = computed(() => itemsCarrito.value.filter(i => i.tipo === 'producto'));

    const itemsSeleccionados = computed(() => itemsCarrito.value.filter(i => i.seleccionado));
    const toursSeleccionados = computed(() => itemsSeleccionados.value.filter(i => i.tipo === 'paquete'));
    const productosSeleccionados = computed(() => itemsSeleccionados.value.filter(i => i.tipo === 'producto'));

    const todoSeleccionado = computed(() =>
        itemsCarrito.value.length > 0 && itemsCarrito.value.every(i => i.seleccionado)
    );

    const cartCount = computed(() => itemsCarrito.value.length);

    const subtotalTours = computed(() =>
        toursSeleccionados.value.reduce((sum, i) => sum + (Number(i.precio) * i.cantidad), 0)
    );
    const subtotalProductos = computed(() =>
        productosSeleccionados.value.reduce((sum, i) => sum + (Number(i.precio) * i.cantidad), 0)
    );
    
    const tarifaEcologica = computed(() => Math.round(subtotalTours.value * 0.01));
    const totalFinal = computed(() => subtotalTours.value + subtotalProductos.value + tarifaEcologica.value);

    // ── Acciones ──────────────────────────────────────────────────────────

    /** Sincroniza el carrito local con el del usuario autenticado */
    const cargarDesdeBackend = async () => {
        const token = localStorage.getItem('token');
        if (!token) return;

        try {
            const res = await axios.get('api/carrito/');
            if (res.data && Array.isArray(res.data)) {
                const prevSeleccion = new Map(
                    itemsCarrito.value.map(i => [`${i.tipo}:${i.id}`, i.seleccionado !== false])
                );
                itemsCarrito.value = res.data.map(item => {
                    const clave = `${item.tipo}:${item.item_id}`;
                    const stockParsed = item.stock !== null && item.stock !== undefined && !Number.isNaN(Number(item.stock))
                        ? Number(item.stock)
                        : null;
                    return {
                        id: item.item_id, // ID del producto o paquete
                        db_id: item.id,   // ID único de la fila en la tabla Items
                        tipo: item.tipo,
                        nombre: item.nombre,
                        precio: item.precio,
                        imagen: item.imagen,
                        subtitulo: item.subtitulo,
                        cantidad: Math.max(1, Number(item.cantidad) || 1),
                        seleccionado: prevSeleccion.has(clave) ? prevSeleccion.get(clave) : true,
                        fecha_reserva: item.fecha_reserva || (item.tipo_paquete === 'fijo' ? (item.fecha_realizacion || null) : null),
                        tipo_paquete: item.tipo_paquete,
                        fecha_realizacion: item.fecha_realizacion,
                        stock: stockParsed,
                        disponible: item.disponible !== undefined ? Boolean(item.disponible) : true,
                        uuid: crypto.randomUUID()
                    };
                });
            }
        } catch (e) {

            console.error('Error al cargar carrito:', e);
        }
    };

    /** Reinicia el estado del carrito (útil al cambiar de cuenta) */
    const resetearCarrito = () => {
        initLocal();
    };

    const agregarItem = (item) => {
        const incomingStock = item.stock !== null && item.stock !== undefined && !Number.isNaN(Number(item.stock))
            ? Number(item.stock)
            : null;

        // Agrupamos por ID y Tipo para evitar duplicados en la lista (tanto productos como paquetes)
        const yaExiste = itemsCarrito.value.find(
            i => i.id === item.id && i.tipo === item.tipo
        );
        
        if (yaExiste) {
            if (incomingStock !== null) yaExiste.stock = incomingStock;
            yaExiste.disponible = item.disponible ?? yaExiste.disponible ?? true;
            if (item.fecha_reserva) yaExiste.fecha_reserva = item.fecha_reserva;

            const maxStock = typeof yaExiste.stock === 'number' && Number.isFinite(yaExiste.stock)
                ? yaExiste.stock
                : null;
            if (maxStock !== null && (yaExiste.cantidad || 1) >= maxStock) {
                return false;
            }

            const anterior = yaExiste.cantidad || 1;
            yaExiste.cantidad = anterior + 1;
            
            // Si tiene db_id, sincronizar con backend (opcional, pero recomendado para persistencia)
            if (yaExiste.db_id) {
                axios.patch(`api/carrito/${yaExiste.db_id}/`, { cantidad: yaExiste.cantidad })
                .catch(err => {
                    console.error('Error al sincronizar cantidad extra:', err);
                    yaExiste.cantidad = anterior;
                });
            }
            return true;
        } else {
            if (incomingStock !== null && incomingStock <= 0) {
                return false;
            }
            itemsCarrito.value = [
                ...itemsCarrito.value,
                {
                    ...item,
                    stock: incomingStock,
                    disponible: item.disponible ?? true,
                    uuid: crypto.randomUUID(),
                    cantidad: Math.max(1, Number(item.cantidad) || 1),
                    seleccionado: true
                }
            ];
            return true;
        }
    };

    const eliminarItem = (uuid) => {
        // 1. Sincronizar con backend si existe db_id
        const item = itemsCarrito.value.find(i => i.uuid === uuid);
        if (item && item.db_id) {
            axios.delete(`api/carrito/${item.db_id}/`).catch(err => {
                console.error('Error al eliminar ítem del servidor:', err);
            });
        }

        // 2. Eliminar localmente
        itemsCarrito.value = itemsCarrito.value.filter(
            i => i.uuid !== uuid
        );
    };


    const actualizarCantidad = (uuid, nuevaCantidad) => {
        const item = itemsCarrito.value.find(i => i.uuid === uuid);
        if (item) {
            const parsed = Number(nuevaCantidad);
            let val = Number.isFinite(parsed) ? Math.max(1, Math.trunc(parsed)) : 1;
            if (typeof item.stock === 'number' && Number.isFinite(item.stock) && item.stock > 0) {
                val = Math.min(val, item.stock);
            }
            const anterior = item.cantidad;
            if (val === anterior) return;
            item.cantidad = val;

            // Sincronizar con backend
            if (item.db_id) {
                axios.patch(`api/carrito/${item.db_id}/`, { cantidad: val })
                .catch(err => {
                    console.error('Error al sincronizar cantidad:', err);
                    item.cantidad = anterior;
                });
            }
        }
    };

    const actualizarFecha = async (uuid, nuevaFecha) => {
        const item = itemsCarrito.value.find(i => i.uuid === uuid);
        if (!item) return { ok: false, fechaActual: null };

        const anterior = item.fecha_reserva;
        const fechaNormalizada = nuevaFecha || null;
        item.fecha_reserva = fechaNormalizada;

        // Si tiene db_id y hay fecha válida, sincronizar con backend
        if (item.db_id && fechaNormalizada) {
            try {
                await axios.patch(`api/carrito/${item.db_id}/`, { fecha_reserva: fechaNormalizada });
                return { ok: true, fechaActual: item.fecha_reserva };
            } catch (err) {
                console.error('Error al sincronizar fecha:', err);
                item.fecha_reserva = anterior;
                return {
                    ok: false,
                    error: err?.response?.data?.error || err?.response?.data?.detail || 'No pudimos actualizar la fecha de la reserva.',
                    fechaActual: anterior || null,
                };
            }
        }
        return { ok: true, fechaActual: item.fecha_reserva };
    };

    const vaciarCarrito = () => {
        itemsCarrito.value = [];
    };

    const toggleSeleccion = (uuid) => {
        const item = itemsCarrito.value.find(i => i.uuid === uuid);
        if (item) item.seleccionado = !item.seleccionado;
    };

    const seleccionarTodos = () => {
        itemsCarrito.value.forEach(i => { i.seleccionado = true; });
    };

    const deseleccionarTodos = () => {
        itemsCarrito.value.forEach(i => { i.seleccionado = false; });
    };

    const estaEnCarrito = (id, tipo) => {
        return itemsCarrito.value.some(i => i.id === id && i.tipo === tipo);
    };

    return {
        itemsCarrito,
        tours,
        productos,
        itemsSeleccionados,
        toursSeleccionados,
        productosSeleccionados,
        todoSeleccionado,
        cartCount,
        subtotalTours,
        subtotalProductos,
        tarifaEcologica,
        totalFinal,
        agregarItem,
        eliminarItem,
        actualizarCantidad,
        actualizarFecha,
        vaciarCarrito,
        estaEnCarrito,
        toggleSeleccion,
        seleccionarTodos,
        deseleccionarTodos,
        cargarDesdeBackend,
        resetearCarrito
    };
}
