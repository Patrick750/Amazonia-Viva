/**
 * Utilidades de fecha y hora alineadas a la zona horaria oficial del backend: America/Bogota (UTC-5).
 */

export const ZONA_HORARIA_COLOMBIA = 'America/Bogota';

/**
 * Devuelve la fecha actual en Colombia en formato YYYY-MM-DD.
 */
export const hoyEnColombia = () =>
  new Date().toLocaleDateString('en-CA', { timeZone: ZONA_HORARIA_COLOMBIA });

/**
 * Suma (o resta) días calendario a una fecha ISO YYYY-MM-DD sin deriva por zona horaria local.
 */
export const sumarDiasISO = (fechaIso, dias) => {
  if (!fechaIso || typeof fechaIso !== 'string') return '';
  const partes = fechaIso.split('-').map(Number);
  if (partes.length !== 3 || partes.some(Number.isNaN)) return '';
  const [y, m, d] = partes;
  return new Date(Date.UTC(y, m - 1, d + Number(dias || 0))).toISOString().split('T')[0];
};

/**
 * Calcula los días calendario entre hoy (America/Bogota) y una fecha ISO YYYY-MM-DD.
 */
export const diasDesdeHoyColombia = (fechaIso) => {
  if (!fechaIso || typeof fechaIso !== 'string') return null;
  const partes = fechaIso.split('-').map(Number);
  if (partes.length !== 3 || partes.some(Number.isNaN)) return null;
  const [y, m, d] = partes;
  const [hy, hm, hd] = hoyEnColombia().split('-').map(Number);
  return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(hy, hm - 1, hd)) / 86400000);
};

/**
 * Formatea una fecha/hora ISO en español de Colombia usando America/Bogota.
 */
export const formatearFechaHoraColombia = (iso, opciones = {}) => {
  if (!iso) return '—';
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return '—';
  return new Intl.DateTimeFormat('es-CO', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: ZONA_HORARIA_COLOMBIA,
    ...opciones,
  }).format(fecha);
};
