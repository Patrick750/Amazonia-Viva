import axios from 'axios';

const runtimeApiUrl = typeof window !== 'undefined' ? window.__APP_CONFIG__?.VITE_API_URL : '';
const baseURL = runtimeApiUrl || import.meta.env.VITE_API_URL || 'https://apiamazoniaviva.workingdevs.tech/';
const clienteAxios = axios.create({ baseURL });
const tokenClient = axios.create({ baseURL });
let renovacion = null;

clienteAxios.interceptors.request.use(config => {
    const token = localStorage.getItem('token');
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
});

clienteAxios.interceptors.response.use(response => response, async error => {
    const original = error.config;
    if (error.response?.status !== 401 || !original ||
        /(?:login\/|confirmar-password\/|token\/refresh\/|auth\/)/.test(original.url || '')) {
        return Promise.reject(error);
    }
    const refresh = localStorage.getItem('refresh_token');
    if (refresh && !original._reintentado) {
        original._reintentado = true;
        try {
            if (!renovacion) {
                renovacion = tokenClient.post('api/token/refresh/', { refresh }).then(({ data }) => {
                    localStorage.setItem('token', data.access);
                    localStorage.setItem('refresh_token', data.refresh);
                    return data.access;
                }).finally(() => { renovacion = null; });
            }
            const access = await renovacion;
            original.headers.Authorization = `Bearer ${access}`;
            // Logout debe invalidar el refresh recién rotado.
            if ((original.url || '').includes('/logout/')) {
                original.data = { refresh_token: localStorage.getItem('refresh_token') };
            }
            return clienteAxios(original);
        } catch {
            // La renovación inválida requiere un nuevo inicio de sesión.
        }
    }
    ['token', 'refresh_token', 'rol', 'email', 'nombre', 'apellido', 'nombre_usuario', 'nombre_empresa', 'nombre_agencia', 'foto_url'].forEach(key => localStorage.removeItem(key));
    const rutaActual = `${window.location.pathname}${window.location.search}${window.location.hash}`;
    const redirectParam = rutaActual && !rutaActual.startsWith('/auth/')
        ? `?redirect=${encodeURIComponent(rutaActual)}`
        : '';
    window.location.href = `/auth/login${redirectParam}`;
    return Promise.reject(error);
});

export default clienteAxios;
